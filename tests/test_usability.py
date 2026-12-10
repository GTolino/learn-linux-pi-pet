"""Usability: every screen, every button.

Walks the whole menu tree like a person with one button would, and checks:
  * single tap visits every item in a list and wraps back to the start
  * double tap on a "›" item opens it; long press comes back to the same spot
  * every action ends somewhere sensible (menu, message, a view), never an error
  * every message closes with any gesture (except the last "Goodbye" screens)
  * from anywhere, a few long presses always get you back to the pet
  * nothing on screen is cut off with "…"

Run it to print the full map:  python -m tests.test_usability
"""
import random
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from pipet import cli, config
from pipet.pet import mood
from pipet.pet.engine import PetEngine
from pipet.ui import render
from pipet.ui.app import App
from pipet.ui.player import DemoPlayer
from pipet.ui.system import DemoSystem

NOON = time.mktime(time.localtime()[:3] + (14, 0, 0, 0, 0, -1))


class NullDisplay:
    def show(self, img, name=""): pass
    def sleep(self): pass
    def close(self): pass


def new_app():
    tmp = Path(tempfile.mkdtemp())
    engine = PetEngine(tmp / "state.json", tmp / "commands.log", tmp / ".pet",
                       rng=random.Random(1), now=NOON)
    app = App(NullDisplay(), DemoPlayer(), DemoSystem(), engine, clock=lambda: NOON)
    app.refresh_sensors()
    return app


def where(app) -> str:
    if app.message:
        return f"message:{app.message[0]}"
    if app.menu.open:
        return "menu:" + " › ".join(f.title for f in app.menu.stack)
    return f"view:{app.view}"


def go(app, path):
    """Fresh start, open the menu, then follow item numbers like a person would."""
    app.message = None
    app.final_since = None
    app.view = "pet"
    app.menu.close()
    app.press("long")
    for depth, idx in enumerate(path):
        for _ in range(len(app.menu.frame.items)):
            if app.menu.frame.cursor == idx:
                break
            app.press("single")
        assert app.menu.frame.cursor == idx
        app.press("double")
        assert len(app.menu.stack) == depth + 2, f"{path}: item didn't open"


def truncated(text, size, max_w, bold=False) -> bool:
    img, d = render.new_canvas()
    return render.fit(d, text, render.font(size, bold), max_w) != text


ROOT = ["Now playing", "Library", "Playlists", "Previous track", "Playback", "Pet",
        "System", "Shut down"]


class Usability(unittest.TestCase):
    def setUp(self):
        self.app = new_app()
        self.map = []

    def idx(self, *labels):
        """Menu path by labels -> indexes (so tests don't break when items move)."""
        app, path = self.app, []
        go(app, [])
        for label in labels:
            texts = [i.text() for i in app.menu.frame.items]
            i = next(n for n, t in enumerate(texts) if t.startswith(label))
            path.append(i)
            go(app, path)
        return path

    def assert_escape(self, app, context):
        for _ in range(len(app.menu.stack) + 2):
            if where(app).startswith("view:"):
                return
            app.press("long")
        self.fail(f"stuck after {context}: {where(app)}")

    def test_root_menu(self):
        go(self.app, [])
        self.assertEqual([i.text() for i in self.app.menu.frame.items], ROOT)

    def test_home_buttons(self):
        a = self.app
        self.assertEqual(where(a), "view:pet")
        title = a.status().track.title
        a.press("single")
        self.assertEqual(a.status().state, "pause")
        a.press("single")
        self.assertEqual(a.status().state, "play")
        a.press("double")
        self.assertNotEqual(a.status().track.title, title)
        a.press("long")
        self.assertEqual(where(a), "menu:Menu")
        a.press("long")
        self.assertEqual(where(a), "view:pet")

    def test_now_playing_view_and_back_to_pet(self):
        a = self.app
        go(a, [])
        a.press("double")                               # "Now playing"
        self.assertEqual(where(a), "view:music")
        a.press("single")                               # still controls music
        self.assertEqual(a.status().state, "pause")
        a.last_press -= config.MENU_TIMEOUT + 1
        a.on_tick()
        self.assertEqual(where(a), "view:pet")          # wanders back to the pet

    def test_every_screen_and_button(self):
        problems = []
        frames = [[]]
        while frames:
            path = frames.pop(0)
            go(self.app, path)
            frame = self.app.menu.frame
            labels = [i.text() for i in frame.items]
            name = where(self.app)

            start, seen = frame.cursor, []
            for _ in labels:
                seen.append(frame.cursor)
                self.app.press("single")
            self.assertEqual(frame.cursor, start, f"{name}: single tap doesn't wrap")
            self.assertEqual(sorted(seen), list(range(len(labels))), f"{name}: unreachable items")

            for idx, item in enumerate(frame.items):
                label = labels[idx]
                if truncated(label, 13, render.W - 30):
                    problems.append(f"{name} › {label!r}: cut off on screen")
                go(self.app, path)
                for _ in range(len(labels)):
                    if self.app.menu.frame.cursor == idx:
                        break
                    self.app.press("single")
                if item.children:
                    frames.append(path + [idx])
                    self.app.press("double")
                    self.assertEqual(len(self.app.menu.stack), len(path) + 2, f"{name} › {label}")
                    self.app.press("long")
                    self.assertEqual(self.app.menu.frame.cursor, idx, f"{name} › {label}: back lost position")
                    self.map.append(f"{name} › {label}  ⟶  opens list")
                    continue
                depth = len(self.app.menu.stack)
                self.app.press("double")
                self.assertFalse(self.app.message and self.app.message[0] == "Oops",
                                 f"{name} › {label}: {self.app.message}")
                after = where(self.app)
                if self.app.message:
                    title, lines, footer = self.app.message
                    for line in lines:
                        if truncated(line.lstrip("*"), 13, render.W - 12, line.startswith("*")):
                            problems.append(f"message {title!r}: line {line!r} cut off")
                    if self.app.final_since:
                        for gesture in ("single", "double", "long"):
                            self.app.press(gesture)
                            self.assertEqual(self.app.message[0], title, f"{title}: {gesture} replaced it")
                        self.map.append(f"{name} › {label}  ⟶  shows '{title}' and locks the buttons")
                        continue
                    for gesture in ("single", "double", "long"):
                        snapshot = (list(self.app.menu.stack), self.app.message)
                        self.app.press(gesture)
                        self.assertIsNone(self.app.message, f"{title}: {gesture} didn't close it")
                        self.app.menu.stack, self.app.message = snapshot
                    self.app.press("single")
                    outcome = f"shows '{title}'"
                elif not self.app.menu.open:
                    outcome = f"closes menu ({self.app.view})"
                elif len(self.app.menu.stack) < depth:
                    outcome = "goes back one level"
                else:
                    outcome = "stays (setting changed)"
                self.map.append(f"{name} › {label}  ⟶  {outcome}   [{after}]")
                self.assert_escape(self.app, f"{name} › {label}")
        self.assertEqual(problems, [], "\n".join(problems))

    def test_home_screen_text_fits(self):
        """Every mood's speech fits the bubble (at the smallest font, at most)."""
        img, d = render.new_canvas()
        app = self.app
        for kind, detail in [("new_command", "systemctl"), ("level_up", "12"),
                             ("achievement", "Edited a file with nano"),
                             ("confused", "pythonn3"), ("revived", ""),
                             ("said", "Hello, Mochi123456! Your missions: pet mission"),
                             ("mission", "06 Your first script"), ("mission", "07 DJ from the terminal")]:
            app.engine.state.last_event = {"kind": kind, "detail": detail, "at": NOON}
            m = app.engine.mood(NOON, app.vitals, True)
            self.assertLessEqual(len(render.wrap(d, m.speech, render.font(9), render.W - 124)), 4, m.speech)
        for level in range(1, 11):
            app.engine.state.xp = app.engine.rules["xp"]["levels"][min(level, 11) - 1]
            app.engine.state.fainted, app.engine.state.rescue = True, None
            app.engine.tick(NOON, False)
            m = app.engine.mood(NOON)
            self.assertLessEqual(len(render.wrap(d, m.speech, render.font(9), render.W - 124)), 4,
                                 f"level {level}: {m.speech}")
        for c in [c for t in app.engine.curriculum for c in t["commands"]]:
            line = f"Never tasted `{c['name']}`: {mood._sentence(c['hint'])} Try: {c['try']}"
            self.assertNotIn("?.", line)
            self.assertLessEqual(len(render.wrap(d, line, render.font(9), render.W - 124)), 4, line)
            for text, bold in ((c["name"], True), (c["hint"], False), (f"try: {c['try']}", False)):
                self.assertFalse(truncated(text, 13, render.W - 12, bold), f"Try next: {text!r} cut off")

    def test_menu_closes_by_itself(self):
        a = self.app
        a.press("long")
        a.last_press -= config.MENU_TIMEOUT + 1
        a.on_tick()
        self.assertEqual(where(a), "view:pet")

    def test_sleep_timer_pauses_music(self):
        a = self.app
        go(a, self.idx("Playback", "Sleep timer"))
        a.press("single")          # 15 minutes
        a.press("double")
        self.assertIsNotNone(a.sleep_at)
        a.sleep_at = time.monotonic() - 1
        a.on_tick()
        self.assertEqual(a.status().state, "pause")

    def test_dangerous_items_default_to_no(self):
        a = self.app
        for path in (self.idx("System", "Reboot"), self.idx("Shut down")):
            go(a, path)
            self.assertEqual(a.menu.frame.cursor, 0)
            self.assertTrue(a.menu.frame.items[0].text().startswith("No"), path)
            a.press("double")
            self.assertEqual(len(a.menu.stack), len(path), f"{path}: 'No' didn't go back")

    def test_final_screen_unlocks_if_nothing_happens(self):
        a = self.app
        go(a, self.idx("Shut down")); a.press("single"); a.press("double")
        self.assertIsNotNone(a.final_since)
        a.final_since -= 91
        a.on_tick()
        self.assertIsNone(a.final_since)
        a.press("single")
        a.press("long")
        self.assertEqual(where(a), "menu:Menu")

    def test_shutdown_reaches_the_system(self):
        a = self.app
        with mock.patch.object(a.sys, "poweroff") as off:
            go(a, self.idx("Shut down")); a.press("single"); a.press("double")
            off.assert_called_once()

    def test_empty_library_and_broken_mpd(self):
        a = self.app
        with mock.patch.object(a.player, "artists", return_value=[]), \
             mock.patch.object(a.player, "playlists", return_value=[]):
            for path in ([1], [2]):
                go(a, path)
                a.press("double")
                self.assertEqual(len(a.menu.stack), 1)
        with mock.patch.object(a.player, "artists", side_effect=ConnectionError("mpd down")):
            go(a, [])
            a.press("single"); a.press("double")
            self.assertEqual(a.message[0], "Oops")
            a.press("single")
            self.assertEqual(where(a), "view:pet")

    def test_button_command_forwards_to_screen(self):
        sent = []
        with mock.patch("pipet.events.send", side_effect=lambda g: sent.append(g) or True):
            for g in ("single", "double", "long"):
                cli.cmd_button(mock.Mock(gesture=g))
        self.assertEqual(sent, ["single", "double", "long"])


if __name__ == "__main__":
    t = Usability("test_every_screen_and_button")
    t.setUp()
    t.test_every_screen_and_button()
    print("\n".join(t.map))
