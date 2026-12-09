"""Changing the pet without changing the code, and the things that used to break it.

  * a new stat in rules.toml just works: it decays, commands feed it, the screen draws it
  * numbers in [gains] change how much each thing gives
  * a typo in rules.toml says exactly what's wrong
  * a new badge is one line in achievements.py
  * brains saved by older versions, or edited by hand, never crash the screen
  * a new pet doesn't eat the commands typed for the old one
  * a full SD card doesn't crash the screen
"""
import copy
import json
import random
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from pipet import cli
from pipet.pet import achievements, faces, model
from pipet.pet.achievements import Achievement, uses
from pipet.pet.engine import PetEngine
from pipet.pet.rules import RulesError, check_rules, load_rules
from pipet.pet.state import CommandEvent, PetState
from pipet.ui import render
from pipet.ui.menu import Item, Menu

RULES = load_rules()


def hatched(rules, now):
    """A new pet that's out of its egg."""
    st = PetState.newborn(rules, now)
    st.hatched = True
    return st
NOON = time.mktime(time.localtime()[:3] + (14, 0, 0, 0, 0, -1))
HOUR = 3600


def rules_with(**changes) -> dict:
    """A copy of the real rules, with some sections replaced or added."""
    rules = copy.deepcopy(RULES)
    for path, value in changes.items():
        table = rules
        *parents, last = path.split("__")
        for p in parents:
            table = table.setdefault(p, {})
        table[last] = value
    check_rules(rules)
    return rules


def command(name, at, **flags):
    return CommandEvent(at, 0, [name], **flags)


class NewStat(unittest.TestCase):
    def setUp(self):
        self.rules = rules_with(stats__energy={"label": "NRG", "max": 50, "start": 40, "decay_per_hour": 2},
                                gains__new_command={"food": 10, "fun": 5, "xp": 10, "energy": 3})

    def test_it_decays_and_commands_feed_it(self):
        st = hatched(self.rules, NOON)
        self.assertEqual(st.stats["energy"], 40)
        model.tick(st, self.rules, NOON + 2 * HOUR, False)
        self.assertAlmostEqual(st.stats["energy"], 36)
        model.apply_command(st, command("ls", NOON + 2 * HOUR), self.rules)
        self.assertAlmostEqual(st.stats["energy"], 39)

    def test_an_old_pet_gets_the_new_stat(self):
        old = PetState.newborn(RULES, NOON).to_dict()
        st = PetState.from_dict(old, self.rules)
        self.assertEqual(st.stats["energy"], 40)

    def test_the_screen_draws_every_stat(self):
        home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home, True)
        engine = PetEngine(home / "state.json", home / "commands.log", home / ".pet",
                           rules=self.rules, now=NOON)
        bars = engine.stat_bars()
        self.assertEqual([label for label, _ in bars], ["FOOD", "FUN", "NRG"])
        self.assertEqual(bars[2][1], 80)                       # 40 of 50
        img = render.pet_home("(◕‿‿◕)", "hi", "Mochi", 1, bars, 0)
        self.assertEqual(img.size, (render.W, render.H))


class Tuning(unittest.TestCase):
    def test_gains_come_from_the_rules(self):
        rules = rules_with(gains__new_command={"food": 1, "xp": 99})
        st = PetState.newborn(rules, NOON)
        food, fun = st.stats["food"], st.stats["fun"]
        model.apply_command(st, command("ls", NOON), rules)
        self.assertEqual(st.stats["food"], food + 1)
        self.assertEqual(st.stats["fun"], fun, "no fun line: no fun")
        self.assertGreaterEqual(st.xp, 99)

    def test_a_missing_gains_section_means_nothing_happens(self):
        rules = copy.deepcopy(RULES)
        del rules["gains"]["pipe_or_redirect"]
        st = PetState.newborn(rules, NOON)
        model.apply_command(st, command("ls", NOON), rules)
        food = st.stats["food"]
        model.apply_command(st, CommandEvent(NOON + 1, 0, ["ls", "grep"], pipe=True), rules)
        self.assertEqual(st.stats["food"], food + rules["gains"]["new_command"]["food"])

    def test_typos_say_what_is_wrong(self):
        broken = [
            ("stats__food__decay_per_hour", "four", "decay_per_hour"),
            ("gains__new_command", {"fod": 10}, "fod"),
            ("xp__levels", [0, 100, 40], "levels"),
            ("faint__revive_to", {"food": "lots"}, "food"),
        ]
        for path, value, mentions in broken:
            with self.assertRaises(RulesError, msg=path) as caught:
                rules_with(**{path: value})
            self.assertIn(mentions, str(caught.exception))
            self.assertIn("rules.toml", str(caught.exception))


class NewBadge(unittest.TestCase):
    def test_one_line_adds_a_badge(self):
        dj = Achievement("dj", "Played with mpc", uses("mpc"))
        with mock.patch.object(achievements, "ACHIEVEMENTS", achievements.ACHIEVEMENTS + [dj]), \
             mock.patch.dict(achievements.TITLES, {"dj": dj.title}):
            st = PetState.newborn(RULES, NOON)
            events = model.apply_command(st, command("mpc", NOON), RULES)
        self.assertIn("dj", st.achievements)
        self.assertIn("Played with mpc", [e.detail for e in events])


class Brains(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, True)

    def engine(self, rules=None):
        return PetEngine(self.home / "state.json", self.home / "commands.log", self.home / ".pet",
                         rules=rules, rng=random.Random(1), now=NOON)

    def test_brain_from_an_older_version(self):
        old = {"name": "Mochi", "food": 33.0, "fun": 44.0, "gained_this_hour": 12.0,
               "rewarded_programs": [], "xp": 50}
        (self.home / "state.json").write_text(json.dumps(old))
        st = self.engine().state
        self.assertEqual((st.name, st.stats["food"], st.stats["fun"], st.xp), ("Mochi", 33.0, 44.0, 50))
        self.assertEqual(st.gained_this_hour, {"food": 12.0})

    def test_hand_edited_nonsense_is_kept_not_crashed_on(self):
        for nonsense in ({"stats": {"food": "lots"}}, {"xp": "ten"}, {"known": {"ls": 3}},
                         {"active_days": ["yesterday"]}, {"fainted": "no"}):
            (self.home / "state.json").write_text(json.dumps(nonsense))
            with mock.patch("builtins.print"):
                e = self.engine()
            self.assertEqual(e.state.name, "Pet", nonsense)
            backups = list(self.home.glob("state.broken-*.json"))
            self.assertEqual(len(backups), 1, nonsense)
            backups[0].unlink()
            e.tick(NOON + 60, False)                           # and it runs fine

    def test_a_new_pet_does_not_eat_the_old_log(self):
        log = self.home / "commands.log"
        log.write_text("".join(f"{NOON - 999}\t0\t\tcmd{i}\n" for i in range(50)))
        e = self.engine()                                       # no state.json: a new pet
        self.assertEqual(e.poll(), 0)
        self.assertEqual(e.state.known, {})
        with log.open("a") as f:
            f.write(f"{NOON}\t0\t\tls\n")
        self.assertEqual(e.poll(), 1)

    def test_a_full_sd_card_does_not_crash_the_screen(self):
        e = self.engine()
        with mock.patch("os.replace", side_effect=OSError(28, "No space left on device")), \
             mock.patch("builtins.print") as said:
            self.assertFalse(e.save())
            self.assertFalse(e.save())
        self.assertEqual(said.call_count, 1, "say it once, not every minute")
        self.assertEqual(list(self.home.glob("*.tmp")), [], "half-written file left behind")
        self.assertTrue(e.save())


class FaintedPet(unittest.TestCase):
    def test_a_deleted_puzzle_is_hidden_again(self):
        home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home, True)
        e = PetEngine(home / "state.json", home / "commands.log", home / ".pet",
                      rng=random.Random(3), now=NOON)
        e.state.fainted = True
        e.tick(NOON + 60, False)
        shutil.rmtree(home / ".pet")                          # rm -rf ~/.pet
        e.tick(NOON + 120, False)
        self.assertTrue((home / ".pet").exists(), "the pet can never be rescued now")
        e.request(f"revive {e.state.rescue['code']}", NOON + 180)
        self.assertFalse(e.state.fainted)

    def test_cant_eat_but_still_learns_and_keeps_its_hourly_allowance(self):
        st = hatched(RULES, NOON)
        st.fainted, st.stats["food"] = True, 0
        xp = st.xp
        model.apply_command(st, command("ls", NOON), RULES)
        self.assertEqual(st.stats["food"], 0)
        self.assertGreater(st.xp, xp)
        self.assertEqual(st.gained_this_hour.get("food", 0), 0)


class EggScreen(unittest.TestCase):
    def test_a_long_ssh_line_fits(self):
        """12-letter username, longest IPv4 address: no '...' at the smallest size."""
        from PIL import Image, ImageDraw
        text = "ssh abcdefghijkl@255.255.255.255"
        d = ImageDraw.Draw(Image.new("1", (render.W, render.H)))
        self.assertLessEqual(d.textlength(text, font=render.font(10, bold=True)), render.W - 8)
        render.pet_home(faces.FACES["egg_hatching"], "Connect from a laptop", "Egg", None, [], 0, banner=text)

    def test_the_eggs_are_drawn_inside_the_face_area(self):
        """Both drawn eggs stay left of the speech and above the name: nothing overlaps."""
        from PIL import Image, ImageDraw
        for key in ("egg", "egg_hatching"):
            img = Image.new("1", (render.W, render.H), render.WHITE)
            render.DRAWN_FACES[faces.FACES[key]](ImageDraw.Draw(img))
            box = img.point(lambda v: 255 - v).getbbox()           # where the black pixels are
            self.assertIsNotNone(box, key)
            left, top, right, bottom = box
            self.assertGreaterEqual(top, render.HEADER_H, key)
            self.assertLessEqual(bottom, render.NAME_Y, key)
            self.assertLessEqual(right, render.SPEECH_X - 6, key)

    def test_the_screen_reads_the_address_only_while_it_is_an_egg(self):
        from types import SimpleNamespace
        from pipet.ui.app import App
        from pipet.ui.system import DemoSystem
        home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, home, True)
        engine = PetEngine(home / "state.json", home / "commands.log", home / ".pet", now=NOON)
        app = App(SimpleNamespace(), SimpleNamespace(), DemoSystem(), engine, clock=lambda: NOON)
        app.refresh_sensors()
        self.assertEqual(app.addresses, [("wlan0", "192.168.1.42")])
        self.assertTrue(app._on_wifi())
        app.sys.ips = [("eth0", "192.168.1.50")]                    # cable only
        self.assertFalse(app._on_wifi())
        engine.state.hatched = True
        app.refresh_sensors()
        self.assertEqual(app.addresses, [])


class NetworkScreen(unittest.TestCase):
    def show(self, ips):
        from types import SimpleNamespace
        from pipet.ui.menu_tree import MenuTree
        from pipet.ui.system import DemoSystem
        shown = []
        system = DemoSystem()
        system.ips = ips
        app = SimpleNamespace(sys=system, show_message=lambda title, lines: shown.append(lines))
        MenuTree(app).show_network()
        return shown[0]

    def test_shows_wifi_router_and_mac(self):
        lines = self.show([("eth0", "192.168.1.50"), ("wlan0", "192.168.1.42")])
        self.assertEqual(lines[:3], ["*Wi-Fi: 192.168.1.42", "Router: 192.168.1.1", "MAC: b8:27:eb:12:34:56"])

    def test_says_so_when_not_on_wifi(self):
        self.assertEqual(self.show([("eth0", "192.168.1.50")])[0], "*Wi-Fi: not connected")


class RouterScreen(unittest.TestCase):
    def test_reads_the_router_from_the_default_route(self):
        from pipet.ui.system import parse_default_route
        self.assertEqual(parse_default_route(
            "default via 192.168.1.1 dev wlan0 proto dhcp src 192.168.1.42 metric 600\n"), "192.168.1.1")
        self.assertIsNone(parse_default_route(""))

    def test_reads_the_mac_address(self):
        from pipet.ui.system import mac_address
        net = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, net, True)
        (net / "wlan0").mkdir()
        (net / "wlan0" / "address").write_text("b8:27:eb:aa:bb:cc\n")
        self.assertEqual(mac_address("wlan0", str(net)), "b8:27:eb:aa:bb:cc")
        self.assertIsNone(mac_address("eth9", str(net)))


class Menus(unittest.TestCase):
    def test_an_empty_list_does_not_crash(self):
        menu = Menu()
        menu.start("Menu", [Item("Nothing here", children=lambda: [])])
        menu.select()
        menu.down()
        self.assertEqual(len(menu.stack), 1)


class PetCommand(unittest.TestCase):
    def test_status_of_an_egg(self):
        import io
        from contextlib import redirect_stdout
        for addresses, expected in (([("eth0", "10.0.0.5")], "raspi-config"),
                                    ([("wlan0", "10.0.0.6")], "hatching")):
            out = io.StringIO()
            with mock.patch.object(cli, "_state", return_value=PetState.newborn(RULES, NOON)), \
                    mock.patch("pipet.ui.system.ip_addresses", return_value=addresses), redirect_stdout(out):
                cli.cmd_status(None)
            self.assertIn(expected, out.getvalue())

    def test_only_a_fresh_answer_counts(self):
        st = PetState.newborn(RULES, NOON)
        st.last_event = {"kind": "said", "detail": "Hello, Old!", "at": NOON - 5}
        self.assertIsNone(cli._reply_since(st, NOON))
        st.last_event = {"kind": "new_command", "detail": "ls", "at": NOON + 1}
        self.assertIsNone(cli._reply_since(st, NOON))
        st.last_event = {"kind": "said", "detail": "Hello, Mochi!", "at": NOON + 1}
        self.assertEqual(cli._reply_since(st, NOON), "Hello, Mochi!")


if __name__ == "__main__":
    unittest.main()
