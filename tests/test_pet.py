"""The pet's brain: rules, moods, the shell hook, the log reader, vitals, the rescue puzzle.

All with a fake clock, so "24 hours later" takes no time at all.
"""
import copy
import json
import os
import random
import shutil
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from pipet.pet import faces, model, mood, rescue
from pipet.pet.engine import PetEngine
from pipet.pet.rules import load_curriculum, load_rules
from pipet.pet.state import CommandEvent, PetState
from pipet.pet.sources import CommandLog, Vitals, VitalsReader, parse_line

RULES = load_rules()
CURRICULUM = load_curriculum()
NOON = time.mktime(time.localtime()[:3] + (14, 0, 0, 0, 0, -1))
HOUR = 3600
HOOK = Path(__file__).parent.parent / "config" / "shell" / "pet-hook.bash"


def fresh(now=NOON) -> PetState:
    """A pet that has hatched (a newborn is an egg: see the Egg tests)."""
    st = PetState.newborn(RULES, now)
    st.hatched = True
    return st


def run(state, names, at, code=0, pipe=False, redirect=False, sudo=False):
    return model.apply_command(state, CommandEvent(at, code, names, pipe, redirect, sudo), RULES)


class Feeding(unittest.TestCase):
    def test_new_command_is_a_feast(self):
        st = fresh()
        food, fun = st.stats["food"], st.stats["fun"]
        events = run(st, ["ls"], NOON)
        self.assertEqual(st.stats["food"], food + RULES["gains"]["new_command"]["food"])
        self.assertEqual(st.stats["fun"], fun + RULES["gains"]["new_command"]["fun"])
        self.assertIn("ls", st.known)
        self.assertIn("new_command", [e.kind for e in events])
        self.assertIn("first_command", st.achievements)

    def test_repeating_a_command_quickly_gives_nothing(self):
        st = fresh()
        run(st, ["ls"], NOON)
        food = st.stats["food"]
        run(st, ["ls"], NOON + 60)
        self.assertEqual(st.stats["food"], food)                       # inside the 10 minute window
        run(st, ["ls"], NOON + 60 + 11 * 60)
        self.assertEqual(st.stats["food"], food + RULES["gains"]["known_command"]["food"])
        self.assertEqual(st.known["ls"]["count"], 3)

    def test_spam_is_capped_per_hour(self):
        st = fresh()
        st.stats["food"] = 0
        for i, name in enumerate(f"cmd{i}" for i in range(20)):
            run(st, [name], NOON + i)
        self.assertEqual(st.stats["food"], RULES["stats"]["food"]["max_gain_per_hour"])
        run(st, ["another"], NOON + HOUR)                      # a new hour: hungry again
        self.assertGreater(st.stats["food"], RULES["stats"]["food"]["max_gain_per_hour"])

    def test_pipes_and_redirects(self):
        st = fresh()
        run(st, ["ls"], NOON)
        run(st, ["grep"], NOON)
        food = st.stats["food"]
        run(st, ["ls", "grep"], NOON + 1, pipe=True)
        self.assertEqual(st.stats["food"], food + RULES["gains"]["pipe_or_redirect"]["food"])
        run(st, ["echo"], NOON + 2, redirect=True)
        run(st, ["apt"], NOON + 3, sudo=True)
        for key in ("first_pipe", "first_redirect", "first_sudo"):
            self.assertIn(key, st.achievements)

    def test_command_not_found_confuses(self):
        st = fresh()
        food = st.stats["food"]
        events = run(st, ["sl"], NOON, code=127)
        self.assertEqual([e.kind for e in events], ["confused"])
        self.assertEqual(st.stats["food"], food)
        self.assertNotIn("sl", st.known)
        m = mood.current(st, RULES, CURRICULUM, NOON + 5)
        self.assertEqual(m.key, "confused")
        self.assertIn("`sl`", m.speech)

    def test_special_achievements(self):
        st = fresh()
        run(st, ["man"], NOON)
        run(st, ["nano"], NOON)
        run(st, ["./script"], NOON)
        for key in ("read_the_manual", "editor", "scripter"):
            self.assertIn(key, st.achievements)

    def test_levels_and_cravings_unlock(self):
        st = fresh()
        self.assertEqual(model.level(st, RULES), 1)
        tier1 = {c["name"] for c in CURRICULUM[0]["commands"]}
        self.assertTrue({c["name"] for c in model.cravings(st, RULES, CURRICULUM, 50)} <= tier1)
        events = []
        for i, c in enumerate(CURRICULUM[0]["commands"]):
            events += run(st, [c["name"]], NOON + i * 700)
        self.assertGreaterEqual(model.level(st, RULES), 3)
        self.assertIn("level_up", [e.kind for e in events])
        names = {c["name"] for c in model.cravings(st, RULES, CURRICULUM, 50)}
        self.assertTrue(names & {c["name"] for c in CURRICULUM[1]["commands"]}, "tier 2 not unlocked")
        self.assertFalse(names & tier1, "already-known commands still craved")

    def test_streak(self):
        st = fresh()
        for d in range(7):
            run(st, ["ls"], NOON + d * 24 * HOUR)
        self.assertIn("streak_7", st.achievements)

    def test_brain_survives_a_round_trip(self):
        st = fresh()
        run(st, ["ls", "grep"], NOON, pipe=True)
        data = json.loads(json.dumps(st.to_dict()))
        data["something_from_the_future"] = 1                  # newer version's field: ignored
        again = PetState.from_dict(data, RULES)
        self.assertEqual(again.known, st.known)
        self.assertEqual(again.achievements, st.achievements)


class TimePasses(unittest.TestCase):
    def test_food_decays_slower_at_night(self):
        day, night = fresh(), fresh()
        model.tick(day, RULES, NOON + 2 * HOUR, False)
        night.last_tick = NOON + 10 * HOUR                     # midnight
        model.tick(night, RULES, NOON + 12 * HOUR, False)
        self.assertAlmostEqual(day.stats["food"], RULES["stats"]["food"]["start"] - 2 * RULES["stats"]["food"]["decay_per_hour"])
        self.assertAlmostEqual(night.stats["food"], RULES["stats"]["food"]["start"] - 2 * RULES["stats"]["food"]["night_decay_per_hour"])

    def test_switched_off_overnight_counts_as_night(self):
        st = fresh()
        evening = NOON + 8 * HOUR                              # 22:00
        st.last_tick = evening
        model.tick(st, RULES, evening + 9.5 * HOUR, False)     # back on at 07:30
        f = RULES["stats"]["food"]
        lost = 1.5 * f["decay_per_hour"] + 8 * f["night_decay_per_hour"]   # 22-23, 07-07:30 + 23-07
        self.assertAlmostEqual(st.stats["food"], f["start"] - lost)

    def test_music_is_fun_until_it_is_boring(self):
        st = fresh()
        st.stats["fun"] = 20
        for m in range(1, 121, 1):
            model.tick(st, RULES, NOON + m * 60, True)
        self.assertGreater(st.stats["fun"], 20)                         # 2 hours of music: nice
        self.assertFalse(model.is_bored(st, RULES, NOON + 119 * 60, True))
        fun = st.stats["fun"]
        for m in range(121, 241):
            model.tick(st, RULES, NOON + m * 60, True)
        self.assertTrue(model.is_bored(st, RULES, NOON + 240 * 60, True))
        self.assertLess(st.stats["fun"], fun)                           # now it's sad
        self.assertEqual(mood.current(st, RULES, CURRICULUM, NOON + 240 * 60, music_playing=True).key,
                         "bored")
        run(st, ["ls"], NOON + 241 * 60)                       # one command fixes it
        self.assertFalse(model.is_bored(st, RULES, NOON + 242 * 60, True))

    def test_music_tops_out(self):
        st = fresh()
        st.stats["fun"] = RULES["music"]["up_to"] + 20
        model.tick(st, RULES, NOON + HOUR, True)
        self.assertLess(st.stats["fun"], RULES["music"]["up_to"] + 20)

    def test_programs_she_starts_are_fun(self):
        st = fresh()
        model.tick(st, RULES, NOON + 60, False, new_programs=2)
        self.assertGreater(st.stats["fun"], RULES["stats"]["fun"]["start"])

    def test_sleeps_when_left_alone(self):
        import datetime
        rules = copy.deepcopy(RULES)
        rules["sleep"]["idle_minutes"] = 45
        st = fresh()
        day = datetime.datetime(2027, 3, 1, 10, 0).timestamp()      # 10:00, local time
        st.last_command_at = st.last_activity_at = day
        self.assertFalse(model.is_sleeping(st, rules, day + 10 * 60, False))
        self.assertTrue(model.is_sleeping(st, rules, day + 50 * 60, False))
        self.assertFalse(model.is_sleeping(st, rules, day + 50 * 60, True))   # music keeps it awake
        rules["sleep"]["idle_minutes"] = 0                                     # 0: no daytime naps...
        self.assertFalse(model.is_sleeping(st, rules, day + 8 * HOUR, False))
        night = datetime.datetime(2027, 3, 1, 23, 30).timestamp()
        st.last_command_at = st.last_activity_at = night
        self.assertTrue(model.is_sleeping(st, rules, night + 15 * 60, False))  # ...but bedtime still

    def test_faints_after_starving_and_is_revived(self):
        st = fresh()
        t = NOON
        while not st.fainted and t < NOON + 10 * 24 * HOUR:
            t += HOUR
            model.tick(st, RULES, t, False)
        self.assertTrue(st.fainted)
        starving_from = st.starving_since
        self.assertGreaterEqual(t - starving_from, RULES["faint"]["starving_hours"] * HOUR)
        run(st, ["whoami"], t + 60)
        self.assertEqual(st.stats["food"], 0, "a fainted pet can't eat")
        self.assertEqual(mood.current(st, RULES, CURRICULUM, t + 60).key, "fainted")
        model.revive(st, RULES, t + 120)
        self.assertFalse(st.fainted)
        self.assertGreaterEqual(st.stats["food"], RULES["faint"]["revive_to"]["food"])
        self.assertIn("rescuer", st.achievements)

    def test_long_gap_is_capped(self):
        st = fresh()
        model.tick(st, RULES, NOON + 30 * 24 * HOUR, False)    # Pi was off for a month
        self.assertFalse(st.fainted, "turning it back on shouldn't find it fainted")


class Moods(unittest.TestCase):
    def test_pi_problems_show_up(self):
        st = fresh()
        ok = Vitals(temp_c=50, cpu_pct=5, mem_avail_pct=60, disk_used_pct=40, procs=100)
        self.assertIn(mood.current(st, RULES, CURRICULUM, NOON, ok).key, ("happy", "neutral"))
        hot = Vitals(temp_c=80, mem_avail_pct=60, disk_used_pct=40)
        self.assertEqual(mood.current(st, RULES, CURRICULUM, NOON, hot).key, "hot")
        for v in (Vitals(undervoltage=True), Vitals(disk_used_pct=95), Vitals(mem_avail_pct=5),
                  Vitals(battery=5, charging=False)):
            m = mood.current(st, RULES, CURRICULUM, NOON, v)
            self.assertNotIn(m.key, ("happy", "neutral"), v)

    def test_hungry_asks_for_a_new_command(self):
        st = fresh()
        st.stats["food"] = 10
        m = mood.current(st, RULES, CURRICULUM, NOON)
        self.assertEqual(m.key, "hungry")
        self.assertIn("`", m.speech)

    def test_every_face_renders_in_the_pi_font(self):
        """DejaVu Sans Mono (on the Pi) must have every character, or she sees empty boxes."""
        from PIL import ImageFont
        candidates = [os.environ.get("PET_FONT_DIR", ""), "/usr/share/fonts/truetype/dejavu"]
        path = next((Path(d) / "DejaVuSansMono.ttf" for d in candidates
                     if d and (Path(d) / "DejaVuSansMono.ttf").exists()), None)
        if path is None:
            self.skipTest("DejaVuSansMono.ttf not found (set PET_FONT_DIR)")
        try:
            from fontTools.ttLib import TTFont
            cmap = TTFont(str(path)).getBestCmap()
            for key, face in faces.FACES.items():
                missing = [c for c in face if ord(c) not in cmap]
                self.assertEqual(missing, [], f"{key}: {face}")
        except ImportError:   # no fontTools: compare against the "missing glyph" box instead
            from PIL import Image, ImageDraw
            f = ImageFont.truetype(str(path), 28)

            def pixels(c):   # works with any Pillow, old or new
                img = Image.new("L", (40, 40))
                ImageDraw.Draw(img).text((4, 4), c, font=f, fill=255)
                return img.tobytes()

            tofu = pixels("\U000F0000")
            for key, face in faces.FACES.items():
                for c in face:
                    self.assertTrue(pixels(c) != tofu, f"{key}: {c!r} would be an empty box")


class Egg(unittest.TestCase):
    """A new pet is an egg that shows how to connect; the first command hatches it."""

    def test_an_egg_does_not_age_in_its_box(self):
        st = PetState.newborn(RULES, NOON)
        self.assertFalse(st.hatched)
        before = dict(st.stats)
        for hour in range(1, 73):                       # three days switched on, nobody around
            model.tick(st, RULES, NOON + hour * HOUR, False)
        model.tick(st, RULES, NOON + 30 * 24 * HOUR, False)   # the clock jumps a month (NTP)
        self.assertEqual(st.stats, before)
        self.assertFalse(st.fainted)
        self.assertIsNone(st.starving_since)

    def test_the_first_command_hatches_it(self):
        st = PetState.newborn(RULES, NOON - 30 * 24 * HOUR)    # wrapped a month ago
        st.stats["food"] = 3
        events = run(st, ["passwd"], NOON)
        self.assertTrue(st.hatched)
        self.assertEqual(st.born, NOON)
        self.assertEqual(st.stats["food"], RULES["stats"]["food"]["start"] + RULES["gains"]["new_command"]["food"])
        self.assertIn("passwd", st.known)
        self.assertIn("first_command", st.achievements)
        self.assertEqual(events[-1].kind, "hatched")
        self.assertEqual(st.last_event["kind"], "hatched")
        m = mood.current(st, RULES, CURRICULUM, NOON + 1)
        self.assertEqual((m.key, m.banner), ("excited", ""))
        self.assertIn("hatched", m.speech)
        run(st, ["ls"], NOON + 60)                       # from now on, a normal pet
        self.assertEqual(st.last_event["kind"], "new_command")

    def test_a_typo_hatches_it_too(self):
        st = PetState.newborn(RULES, NOON)
        run(st, ["sl"], NOON, code=127)
        self.assertTrue(st.hatched)
        self.assertEqual(st.last_event["kind"], "hatched")

    def test_pets_saved_before_eggs_existed_have_hatched(self):
        old = fresh().to_dict()
        del old["hatched"]
        self.assertTrue(PetState.from_dict(old, RULES).hatched)

    def test_the_egg_says_how_to_connect(self):
        st = PetState.newborn(RULES, NOON)
        st.last_event = {"kind": "said", "detail": "hi", "at": NOON}   # the egg still wins
        m = mood.current(st, RULES, CURRICULUM, NOON)
        self.assertEqual((m.key, m.face, m.banner), ("egg", faces.FACES["egg"], "No network yet"))
        self.assertIn("cable", m.speech)
        m = mood.current(st, RULES, CURRICULUM, NOON, addresses=[("eth0", "192.168.1.42")])
        self.assertEqual(m.face, faces.FACES["egg_hatching"])          # cracking: about to hatch
        self.assertRegex(m.banner, r"^ssh \S+@192\.168\.1\.42$")    # the cable's address
        self.assertIn("raspi-config", m.speech)                         # next: Wi-Fi
        m = mood.current(st, RULES, CURRICULUM, NOON,
                         addresses=[("eth0", "192.168.1.42"), ("wlan0", "192.168.1.77")])
        self.assertRegex(m.banner, r"^ssh \S+@192\.168\.1\.77$")    # now the Wi-Fi one
        self.assertIn("hatch", m.speech)

    def test_without_wifi_commands_do_not_hatch_it(self):
        """Hatching is the reward for setting up Wi-Fi, so she's never left cable-only."""
        st = PetState.newborn(RULES, NOON)
        self.assertEqual(model.apply_command(st, CommandEvent(NOON, 0, ["passwd"]), RULES, can_hatch=False), [])
        self.assertFalse(st.hatched)
        self.assertEqual(st.known, {})
        model.apply_command(st, CommandEvent(NOON + 60, 0, ["hostname"]), RULES, can_hatch=True)
        self.assertTrue(st.hatched)
        self.assertEqual(list(st.known), ["hostname"])


class EggOnTheScreen(unittest.TestCase):
    def test_the_engine_asks_about_wifi_only_while_it_is_an_egg(self):
        home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home, True)
        log = home / "commands.log"
        e = PetEngine(home / "state.json", log, home / ".pet", now=NOON)
        asked = []
        def no_wifi():
            asked.append(1)
            return False
        log.write_text(f"{NOON}\t0\t\tpasswd\n")
        e.poll(on_wifi=no_wifi)
        self.assertFalse(e.state.hatched)
        with log.open("a") as f:
            f.write(f"{NOON + 60}\t0\t\thostname\n")
        e.poll(on_wifi=lambda: True)
        self.assertTrue(e.state.hatched)
        with log.open("a") as f:
            f.write(f"{NOON + 120}\t0\t\tls\n")
        e.poll(on_wifi=no_wifi)
        self.assertEqual(len(asked), 1)                  # not asked once it hatched
        self.assertIn("ls", e.state.known)


class Hook(unittest.TestCase):
    """Runs the real hook in a real interactive bash, in a throw-away home folder."""

    def type_into_bash(self, *lines):
        home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home, True)
        rc = home / "rc"
        # like a real login: history switches on after the startup files are read
        rc.write_text("HISTFILE=/dev/null; HISTCONTROL=ignoreboth\n"
                      f"source {HOOK}\n"
                      "PROMPT_COMMAND=true\n"           # something else replaces it...
                      f"source {HOOK}\n"                # ...loading it again puts it back
                      f"source {HOOK}\n"                # ...without doubling it
                      "set -o history\n")
        subprocess.run(["bash", "--rcfile", str(rc), "-i"], input="\n".join(lines + ("exit",)) + "\n",
                       env={"HOME": str(home), "PATH": os.environ["PATH"], "TERM": "dumb"},
                       cwd=home,                           # whatever it types runs in the temp folder
                       capture_output=True, text=True, timeout=20)
        log = home / ".local/state/pet/commands.log"
        return [parse_line(l) for l in log.read_text().splitlines()] if log.exists() else []

    def test_what_gets_logged(self):
        evs = self.type_into_bash("ls -l", "ls | grep x", "sudo -n true", "notacommand123",
                                  " echo secret-password", "FOO=1 ./run.sh && /bin/cat /etc/hosts > /dev/null",
                                  "echo a || echo b", "")
        got = [(e.names, e.exit_code, e.pipe, e.redirect, e.sudo) for e in evs]
        self.assertEqual(got[0], (["ls"], 0, False, False, False))
        self.assertEqual(got[1][0], ["ls", "grep"])
        self.assertTrue(got[1][2])
        self.assertEqual(got[2][0], ["true"])
        self.assertTrue(got[2][4], "sudo flag")
        self.assertEqual(got[3][:2], (["notacommand123"], 127))
        self.assertEqual(got[4][0], ["./script", "cat"])        # own scripts anonymised, paths dropped
        self.assertTrue(got[4][3], "redirect flag")
        self.assertEqual(got[5][0], ["echo", "echo"])
        self.assertFalse(got[5][2], "|| is not a pipe")
        self.assertEqual(len(evs), 6, "leading-space command or empty Enter was logged")
        self.assertNotIn("secret", str(got))

    def test_text_in_quotes_stays_private(self):
        """Words inside quotes are never taken for command names (README: names only)."""
        evs = self.type_into_bash('echo "my password; hunter2"',
                                  "echo 'fix: x && secretthing'",
                                  'echo "a | b"', "echo \"it's\" | wc -l",
                                  "cat <<EOF", "private words", "EOF")
        got = [(e.names, e.pipe) for e in evs]
        self.assertEqual(got[:4], [(["echo"], False), (["echo"], False), (["echo"], False),
                                   (["echo", "wc"], True)])
        self.assertEqual(got[4][0], ["cat"])                   # a heredoc's text isn't commands
        self.assertEqual(len(evs), 5)
        log = str(got)
        for word in ("hunter2", "secretthing", "private", "words"):
            self.assertNotIn(word, log)


class Log(unittest.TestCase):
    def test_reads_only_new_and_complete_lines(self):
        path = Path(tempfile.mkdtemp()) / "commands.log"
        log = CommandLog(path)
        self.assertEqual(log.read_new(), [])                    # no file yet: fine
        path.write_text("100\t0\t\tls\n200\t0\tp\tls gr")
        self.assertEqual([e.names for e in log.read_new()], [["ls"]])
        with path.open("a") as f:
            f.write("ep\ngarbage line\n")
        self.assertEqual([e.names for e in log.read_new()], [["ls", "grep"]])
        self.assertEqual(log.read_new(), [])
        path.write_text("300\t0\t\tpwd\n")                       # she emptied it
        self.assertEqual([e.names for e in log.read_new()], [["pwd"]])
        again = CommandLog(path, log.offset, log.inode)          # after a restart
        self.assertEqual(again.read_new(), [])


class VitalsFromFiles(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, True)

        def put(rel, text):
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        self.put = put
        put("sys/class/thermal/thermal_zone0/temp", "48312\n")
        put("proc/loadavg", "0.42 0.30 0.20 1/123 4567\n")
        put("proc/meminfo", "MemTotal:  948304 kB\nMemFree: 100 kB\nMemAvailable:  474152 kB\n")
        put("proc/uptime", "10800.5 20000.1\n")
        put("proc/stat", "cpu  100 0 100 800 0 0 0 0 0 0\n")

    def proc(self, pid, name, tty, start_ticks):
        fields = ["S", "1", str(pid), str(pid), str(tty)] + ["0"] * 14 + [str(start_ticks)]
        self.put(f"proc/{pid}/stat", f"{pid} ({name}) {' '.join(fields)} 0 0\n")

    def test_reads_the_pi(self):
        r = VitalsReader(root=str(self.root), disk_path=str(self.root))
        v = r.read()
        self.assertAlmostEqual(v.temp_c, 48.312)
        self.assertEqual(v.load1, 0.42)
        self.assertEqual(v.mem_avail_pct, 50.0)
        self.assertEqual(v.uptime_s, 10800.5)
        self.assertIsNone(v.cpu_pct)                              # needs two readings
        self.put("proc/stat", "cpu  150 0 150 900 0 0 0 0 0 0\n")
        self.assertEqual(r.cpu(), 50.0)

    def test_counts_new_programs_she_started(self):
        hz = os.sysconf("SC_CLK_TCK")
        uid = os.getuid()
        self.proc(10, "bash", 34816, 100 * hz)                   # her shell: doesn't count
        self.proc(11, "htop", 34816, 100 * hz)                   # running before we looked
        self.proc(12, "systemd", 0, 1)                           # no terminal: background
        r = VitalsReader(uid=uid, root=str(self.root))
        count, new = r.processes()
        self.assertEqual((count, new), (3, 0))
        self.proc(13, "python3", 34816, 10790 * hz)              # started 10 s before "now"
        self.assertEqual(r.processes()[1], 0)                    # too young
        self.put("proc/uptime", "10900\n")                       # 100 s later
        self.assertEqual(r.processes()[1], 1)
        self.assertEqual(r.processes()[1], 0)                    # counted once only


class Rescue(unittest.TestCase):
    def test_every_puzzle_can_be_solved_with_the_hinted_commands(self):
        for lvl in range(1, 12):
            home = Path(tempfile.mkdtemp())
            self.addCleanup(shutil.rmtree, home, True)
            r = rescue.create(lvl, home / ".pet", rng=random.Random(lvl))
            folder = Path(r["folder"])
            if r["kind"] == "pipe":
                out = subprocess.run(f"sort {folder}/beats.txt | uniq -c | sort -n | tail -1",
                                     shell=True, capture_output=True, text=True).stdout.split()[-1]
            else:
                out = subprocess.run(["grep", "-rho", "code is:\\? [a-z]*-[0-9]*", str(folder)],
                                     capture_output=True, text=True).stdout.split()[-1]
            self.assertTrue(rescue.check(r, out), f"level {lvl} ({r['kind']}): got {out!r}")
            self.assertTrue(rescue.check(r, out.upper() + " "), "case and spaces shouldn't matter")
            self.assertFalse(rescue.check(r, "nope"))

    def test_never_deletes_her_own_pet_folder(self):
        home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home, True)
        (home / ".pet").mkdir()
        (home / ".pet" / "my-notes.txt").write_text("mine!")
        r = rescue.create(1, home / ".pet", rng=random.Random(1))
        self.assertEqual((home / ".pet" / "my-notes.txt").read_text(), "mine!")
        self.assertTrue(r["folder"].endswith(".pet-rescue"))
        self.assertIn(".pet-rescue", r["hint"])


class Engine(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, True)

    def engine(self):
        e = PetEngine(self.home / "state.json", self.home / "commands.log", self.home / ".pet",
                      rng=random.Random(7), now=NOON)
        e.state.hatched = True
        return e

    def test_remembers_everything_across_restarts(self):
        e = self.engine()
        (self.home / "commands.log").write_text(f"{NOON}\t0\t\tls\n{NOON + 1}\t0\t\tpwd\n")
        self.assertEqual(e.poll(), 2)
        e.request("name Mochi", NOON)
        e.save()
        e2 = self.engine()
        self.assertEqual(e2.state.name, "Mochi")
        self.assertEqual(set(e2.state.known), {"ls", "pwd"})
        self.assertEqual(e2.poll(), 0, "commands eaten twice after a restart")

    def test_names(self):
        e = self.engine()
        self.assertIn("Mochi", e.request("name Mochi", NOON))
        self.assertEqual(e.state.name, "Mochi")
        e.request("name " + "x" * 40, NOON)
        self.assertEqual(e.state.name, "Mochi", "too long a name was accepted")
        e.request("name \x1b[31mred", NOON)
        self.assertEqual(e.state.name, "Mochi", "control characters were accepted")

    def test_faint_and_rescue(self):
        e = self.engine()
        e.state.stats["food"] = 0
        e.state.starving_since = NOON - 25 * HOUR
        e.tick(NOON + 60, False)
        self.assertTrue(e.state.fainted)
        self.assertTrue((self.home / ".pet" / rescue.MARKER).exists())
        self.assertNotIn("saved", e.request("revive wrong-00", NOON + 120).lower())
        self.assertTrue(e.state.fainted)
        e.request(f"revive {e.state.rescue['code']}", NOON + 180)
        self.assertFalse(e.state.fainted)
        self.assertFalse((self.home / ".pet").exists(), "puzzle folder left behind")
        self.assertEqual(e.mood(NOON + 200).key, "love")


if __name__ == "__main__":
    unittest.main()
