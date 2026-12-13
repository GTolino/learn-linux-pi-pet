"""Missions: which one you're on, worked out from what the pet knows, and the
celebration when you finish one."""
import io
import random
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from pipet import cli
from pipet.pet import achievements, missions, mood
from pipet.pet.engine import PetEngine
from pipet.pet.rules import RulesError, load_rules
from pipet.pet.state import PetState

NOON = 1_700_000_000
RULES = load_rules()
EVERY = missions.load_missions()


def pet(*commands, badges=(), name="Pet") -> PetState:
    st = PetState.newborn(RULES, NOON)
    st.hatched, st.name = True, name
    for c in commands:
        st.known[c] = {"first": NOON, "count": 1}
    for b in badges:
        st.achievements[b] = NOON
    return st


MISSION_01 = ("whoami", "uname")
MISSION_02 = ("pwd", "ls", "cd", "cat", "man", "cp", "mv", "rm")


class TheList(unittest.TestCase):
    def test_every_mission_file_is_there(self):
        for m in EVERY:
            self.assertTrue(m.path.is_file(), m.file)
            self.assertTrue(missions.goal(m).startswith("Goal: "), m.file)

    def test_every_mission_in_the_folder_is_listed(self):
        files = sorted(p.name for p in (missions.REPO / "missions").glob("[0-9]*.md"))
        self.assertEqual(files, sorted(Path(m.file).name for m in EVERY))

    def test_a_badge_that_doesnt_exist_is_caught(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        (tmp / "m.toml").write_text('[[mission]]\nnumber="01"\ntitle="x"\nfile="x"\nproof=["badge:nope"]\n')
        with self.assertRaises(RulesError):
            missions.load_missions(tmp / "m.toml")

    def test_every_proof_has_words(self):
        for m in EVERY:
            for item in m.proof:
                self.assertNotIn("badge:", missions.describe(item))


class CravingsWait(unittest.TestCase):
    """The pet never asks for a command a later mission teaches: otherwise `Try: git log`
    at level 9 would tick off Mission 12 before she's read it."""

    def test_later_missions_commands_wait(self):
        from pipet.pet import model
        from pipet.pet.rules import load_curriculum
        st = pet(*MISSION_01, *MISSION_02, "tail", "head", "grep", "uniq", "find",
                 badges=("first_pipe", "first_redirect"), name="Mochi")
        st.xp = 5000                                   # every tier unlocked
        self.assertEqual(missions.current(st, EVERY).number, "05")
        craved = {c["name"] for c in model.cravings(st, RULES, load_curriculum(), limit=100)}
        self.assertIn("apt", craved)                   # Mission 05, the current one: fine
        for later in ("git", "python3", "htop", "mpc", "chmod", "systemctl", "ping"):
            self.assertNotIn(later, craved)
        self.assertIn("date", craved)                  # not a mission proof: always fine

    def test_everything_done_hides_nothing(self):
        st = pet(*(i for m in EVERY for i in m.proof if ":" not in i and i != "named"),
                 badges=[i[6:] for m in EVERY for i in m.proof if i.startswith("badge:")], name="Mochi")
        self.assertEqual(missions.saved_for_later(st), set())


class ScriptBadge(unittest.TestCase):
    def test_only_a_script_that_runs_earns_it(self):
        from pipet.pet.state import CommandEvent
        st = pet()
        denied = CommandEvent(NOON, 126, ["./script"])   # before chmod +x: Permission denied
        self.assertNotIn("scripter", achievements.newly_earned(st, denied))
        ran = CommandEvent(NOON, 0, ["./script"])
        self.assertIn("scripter", achievements.newly_earned(st, ran))


class WhereAmI(unittest.TestCase):
    def test_a_new_pet_starts_at_mission_01(self):
        self.assertEqual(missions.current(pet(), EVERY).number, "01")

    def test_naming_it_is_part_of_mission_01(self):
        self.assertEqual(missions.current(pet(*MISSION_01), EVERY).number, "01")
        self.assertEqual(missions.current(pet(*MISSION_01, name="Mochi"), EVERY).number, "02")

    def test_any_order_the_first_unfinished_one_is_current(self):
        st = pet(*MISSION_01, "grep", "uniq", "find", badges=("first_pipe", "first_redirect"), name="Mochi")
        self.assertIn("04", missions.finished(st, EVERY))
        self.assertEqual(missions.current(st, EVERY).number, "02")

    def test_whats_left(self):
        st = pet("grep", badges=("first_pipe",))
        four = next(m for m in EVERY if m.number == "04")
        self.assertEqual([missions.describe(i) for i in missions.missing(st, four)], ["a redirect >", "uniq", "find"])

    def test_the_advanced_one_never_blocks(self):
        everything = [i for m in EVERY for i in m.proof]
        st = pet(*[i for i in everything if ":" not in i and i != "named"],
                 badges=[i[6:] for i in everything if i.startswith("badge:")], name="Mochi")
        self.assertIsNone(missions.current(st, EVERY))
        self.assertIn("All missions done", missions.where(st, EVERY))


class Celebration(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home)

    def engine(self) -> PetEngine:
        return PetEngine(self.home / "state.json", self.home / "commands.log", self.home / ".pet",
                         rng=random.Random(1), now=NOON)

    def type(self, e: PetEngine, *lines: str, at=NOON + 60) -> None:
        with (self.home / "commands.log").open("a") as f:
            for i, names in enumerate(lines):
                f.write(f"{at + i}\t0\t\t{names}\n")
        e.poll()

    def test_finishing_a_mission_is_celebrated_once(self):
        e = self.engine()
        e.state.hatched, e.state.name = True, "Mochi"
        self.type(e, "whoami")
        self.assertNotEqual(e.state.last_event["kind"], "mission")
        self.type(e, "uname", at=NOON + 120)             # new AND finishes it: one bubble says both
        self.assertEqual(e.state.last_event, {"kind": "combo", "at": NOON + 120,
                                              "detail": "Mission 01 done! Yum, `uname`! Next: pet mission"})
        self.type(e, "date", at=NOON + 180)          # something new, but no mission finished
        self.assertEqual(e.state.last_event["kind"], "new_command")

    def test_a_mission_finished_by_a_known_command_has_its_own_bubble(self):
        e = self.engine()
        e.state.hatched = True
        for c in MISSION_01:
            e.state.known[c] = {"first": NOON, "count": 1}
        self.type(e, "pet")
        e.state.name = "Mochi"                     # `pet name Mochi`, then the next command
        self.type(e, "pet", at=NOON + 700)
        self.assertEqual(e.state.last_event["kind"], "mission")

    def test_missions_done_before_the_screen_started_are_not_celebrated_again(self):
        e = self.engine()
        e.state.hatched, e.state.name = True, "Mochi"
        for c in MISSION_01 + MISSION_02:
            e.state.known[c] = {"first": NOON, "count": 1}
        e.save()
        e = self.engine()
        self.type(e, "ls")
        self.assertNotEqual(e.state.last_event["kind"], "mission")


class OneBubble(unittest.TestCase):
    """Several things at once: one bubble, most important first, never too long."""
    def ev(self, kind, detail):
        from pipet.pet.state import Event
        return Event(kind, detail, NOON)

    def test_one_kind_is_left_alone(self):
        self.assertEqual(mood.merged([self.ev("new_command", "ls"), self.ev("new_command", "wc")]), "")

    def test_hatching_speaks_alone(self):
        self.assertEqual(mood.merged([self.ev("new_command", "hostname"),
                                      self.ev("achievement", "First command!"), self.ev("hatched", "")]), "")

    def test_most_important_first(self):
        text = mood.merged([self.ev("new_command", "wc"), self.ev("achievement", "First pipe |"),
                            self.ev("level_up", "5")])
        self.assertEqual(text, "LEVEL 5! Badge: First pipe |! Yum, `wc`!")

    def test_the_longest_ones_still_fit(self):
        from pipet.ui import render
        img, d = render.new_canvas()
        badge = max(achievements.TITLES.values(), key=len)
        for m in EVERY:
            text = mood.merged([self.ev("new_command", "journalctl"), self.ev("achievement", badge),
                                self.ev("level_up", "12"), self.ev("mission", m.label)])
            self.assertTrue(text.startswith(f"Mission {m.number} done!"))
            self.assertLessEqual(len(render.wrap(d, text, render.font(9), render.W - 124)), 4, text)


class PetMission(unittest.TestCase):
    def run_cli(self, fn, st) -> str:
        out = io.StringIO()
        with mock.patch.object(cli, "_state", return_value=st), \
                mock.patch("pipet.pet.sources.VitalsReader.read", return_value=None), redirect_stdout(out):
            fn(None)
        return out.getvalue()

    def test_pet_mission_shows_where_you_are(self):
        out = self.run_cli(cli.cmd_mission, pet(*MISSION_01, name="Mochi"))
        self.assertIn("✓ 01 Say hi", out)
        self.assertIn("→ 02 Feed it", out)
        self.assertIn("Still to try: pwd, ls, cd, cat, man, cp, mv, rm", out)
        self.assertIn("less ", out)
        self.assertIn(missions.GITHUB + "missions/02-feed-it.md", out)

    def test_pet_and_pet_tips_point_to_it(self):
        st = pet(*MISSION_01, name="Mochi")
        for fn in (cli.cmd_status, cli.cmd_tips):
            self.assertIn("Mission 02 Feed it  (0 of 8 done)  → pet mission", self.run_cli(fn, st))


if __name__ == "__main__":
    unittest.main()
