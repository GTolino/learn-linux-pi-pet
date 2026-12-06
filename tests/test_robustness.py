"""Things that must never break the device, whatever happens around it:

  * a broken state.json is kept (never overwritten), and the pet carries on
  * a made-up line in commands.log can't crash the screen
  * a garbled message on the button socket can't make the screen deaf
  * shutting down works even when MPD is broken
"""
import json
import random
import shutil
import socket
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from pipet import events
from pipet.pet.engine import PetEngine
from pipet.pet.sources import CommandLog, parse_line


class Brain(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.home, True)
        self.state = self.home / "state.json"

    def engine(self):
        return PetEngine(self.state, self.home / "commands.log", self.home / ".pet",
                         rng=random.Random(1), now=1_800_000_000)

    def test_broken_brain_is_kept_not_overwritten(self):
        for broken in ('{"name": "Mochi", "food": 50,,}', "", "[1, 2]", '"just text"'):
            self.state.write_text(broken)
            with mock.patch("builtins.print"):
                e = self.engine()
            self.assertEqual(e.state.name, "Pet", "should start fresh")
            backups = list(self.home.glob("state.broken-*.json"))
            self.assertEqual(len(backups), 1, broken)
            self.assertEqual(backups[0].read_text(), broken, "the old brain must be kept as it was")
            e.save()
            self.assertEqual(backups[0].read_text(), broken)
            backups[0].unlink()

    def test_save_and_load(self):
        e = self.engine()
        e.state.name = "Mochi"
        e.save()
        self.assertEqual(json.loads(self.state.read_text())["name"], "Mochi")
        self.assertEqual(self.engine().state.name, "Mochi")
        self.assertEqual(list(self.home.glob("state.broken-*")), [])

    def test_made_up_log_lines_are_skipped(self):
        for line in ("nan\t0\t\tls", "inf\t0\t\tls", "1e20\t0\t\tls", "-5\t0\t\tls", "x\t0\t\tls"):
            self.assertIsNone(parse_line(line), line)
        log = self.home / "commands.log"
        e = self.engine()
        log.write_text(f"nan\t0\t\tls\n1e20\t0\t\tpwd\n{time.time():.0f}\t0\t\twhoami\n")
        self.assertEqual(e.poll(), 1)
        self.assertEqual(set(e.state.known), {"whoami"})
        self.assertEqual(CommandLog(log, e.log.offset, e.log.inode).read_new(), [])


class ButtonSocket(unittest.TestCase):
    def test_garbled_bytes_dont_make_the_screen_deaf(self):
        sock = Path(tempfile.mkdtemp(dir="/tmp")) / "ev.sock"      # short path: Unix socket limit
        self.addCleanup(shutil.rmtree, sock.parent, True)
        listener = events.Listener(sock)
        self.addCleanup(listener.close)
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            s.sendto(b"\xff\xfe single", str(sock))
        self.assertIsInstance(listener.receive(), str)
        self.assertTrue(events.send("double", sock))
        self.assertEqual(listener.receive(), "double")


class IpAddress(unittest.TestCase):
    def test_reads_addresses_like_hostname_dash_i(self):
        from pipet.ui import system
        out = ("2: eth0    inet 192.168.1.50/24 brd 192.168.1.255 scope global dynamic eth0\n"
               "3: wlan0    inet 10.0.0.7/24 brd 10.0.0.255 scope global dynamic wlan0\n")
        with mock.patch.object(system.subprocess, "run",
                               return_value=mock.Mock(stdout=out)) as run:
            self.assertEqual(system.ip_addresses(), [("eth0", "192.168.1.50"), ("wlan0", "10.0.0.7")])
            self.assertEqual(run.call_args[0][0][0], "ip", "it must only read, with `ip`")
        with mock.patch.object(system.subprocess, "run", side_effect=FileNotFoundError):
            self.assertEqual(system.ip_addresses(), [])

    def test_screen_shows_how_to_ssh_in(self):
        from tests.test_usability import new_app
        app = new_app()
        app.tree.show_address()
        title, lines, _ = app.message
        self.assertEqual(title, "IP address")
        self.assertTrue(lines[0].endswith("@pi-pet.local"))
        self.assertIn("Wi-Fi: 192.168.1.42", lines)
        app.sys.ips = []
        app.tree.show_address()
        self.assertIn("Not on a network right now", app.message[1])


class Shutdown(unittest.TestCase):
    def test_shutdown_works_when_mpd_is_broken(self):
        from tests.test_usability import new_app
        app = new_app()
        with mock.patch.object(app.player, "pause", side_effect=ConnectionError("mpd down")), \
             mock.patch.object(app.sys, "poweroff") as off:
            app.tree.shutdown()
            off.assert_called_once()
            self.assertEqual(app.message[0], "Goodbye")
            app.final_since = None
            app.sleep_at = time.monotonic() - 1                   # sleep timer fires, MPD down
            app.on_tick()                                         # must not raise


if __name__ == "__main__":
    unittest.main()
