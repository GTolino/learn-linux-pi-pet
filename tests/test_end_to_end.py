"""The whole screen running for real: event loop, button socket, MPD, pisugar-server, pet.

    button press  -> `pet button X` -> Unix socket -> App -> MpdPlayer -> FakeMPD
    battery       -> App -> pisugar.battery() -> FakePiSugar
    she runs grep -> commands.log -> PetEngine -> food goes up, excited face
    `pet name X`  -> Unix socket -> PetEngine -> state.json
"""
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

try:
    import mpd  # noqa: F401
except ImportError:
    mpd = None

from pipet import config, events
from pipet.pet.engine import PetEngine
from tests.fakes import FakeMPD, FakePiSugar


class Recorder:
    def __init__(self):
        self.frames = []
    def show(self, img, name=""): self.frames.append(img)
    def sleep(self): pass
    def close(self): pass


@unittest.skipIf(mpd is None, "pip install python-mpd2")
class EndToEnd(unittest.TestCase):
    def test_buttons_music_and_battery_together(self):
        from pipet.ui.app import App
        from pipet.ui.player import MpdPlayer
        from pipet.ui.system import DemoSystem, RealSystem

        music, battery = FakeMPD(), FakePiSugar(percent=72.6, plugged=False)
        self.addCleanup(music.stop)
        self.addCleanup(battery.stop)
        sock = Path(tempfile.mkdtemp(dir="/tmp")) / "events.sock"   # short path: Unix socket limit
        home = Path(tempfile.mkdtemp())
        log = home / "commands.log"
        engine = PetEngine(home / "state.json", log, home / ".pet")

        class System(DemoSystem):          # real battery reader, demo everything else
            battery = staticmethod(RealSystem().battery)

        with mock.patch.object(config, "PISUGAR_PORT", battery.port), \
             mock.patch.object(config, "EVENT_SOCKET", sock), \
             mock.patch.object(events.config, "EVENT_SOCKET", sock), \
             mock.patch.object(config, "MIN_REDRAW_GAP", 0):
            display = Recorder()
            app = App(display, MpdPlayer("127.0.0.1", music.port), System(), engine)
            with mock.patch("pipet.events.Listener.__init__.__defaults__", (sock,)):
                threading.Thread(target=app.run, daemon=True).start()
                for _ in range(50):
                    if sock.exists():
                        break
                    time.sleep(0.05)

            def press(g):
                self.assertTrue(events.send(g, sock), "screen not listening")
                time.sleep(0.25)

            press("long")                          # menu
            press("double")                        # "Now playing" -> closes
            press("long"); press("single"); press("double")   # Library
            press("double")                        # Shuffle everything
            st = app.status()
            self.assertEqual(st.state, "play")
            self.assertEqual(st.track.title, "One More Time")       # from the file's tags
            self.assertEqual(app.battery.percent, 73)               # from pisugar-server
            press("single")                                          # pause
            self.assertEqual(app.status().state, "pause")
            press("double")                                          # next track
            self.assertEqual(app.status().track.title, "Aerodynamic")
            self.assertGreater(len(display.frames), 5)

            # she types `ls | grep txt` in a terminal: the shell hook writes this line
            food = engine.state.stats["food"]
            frames = len(display.frames)
            with log.open("a") as f:
                f.write(f"{int(time.time())}\t0\tp\tls grep\n")
            for _ in range(40):
                if "grep" in engine.state.known and len(display.frames) > frames:
                    break
                time.sleep(0.1)
            self.assertIn("grep", engine.state.known)
            self.assertGreater(engine.state.stats["food"], food)
            self.assertIn("first_pipe", engine.state.achievements)
            self.assertNotIn(engine.mood(time.time()).key, ("hungry", "sleeping", "neutral"))
            self.assertGreater(len(display.frames), frames, "screen didn't redraw")

            # `pet name Mochi`
            self.assertTrue(events.send("cmd:name Mochi", sock))
            for _ in range(40):
                if engine.state.name == "Mochi":
                    break
                time.sleep(0.05)
            self.assertEqual(engine.state.name, "Mochi")
            app.running = False
            time.sleep(0.1)
            self.assertTrue((home / "state.json").exists())


if __name__ == "__main__":
    unittest.main()
