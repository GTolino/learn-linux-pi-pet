"""Things that must never break the device, whatever happens around it:

  * Wi-Fi: the screen shows the network's real name; a password typo never
    deletes a network that was working
  * a broken state.json is kept (never overwritten), and the pet carries on
  * a made-up line in commands.log can't crash the screen
  * a garbled message on the button socket can't make the screen deaf
  * shutting down works even when MPD is broken
"""
import json
import random
import shutil
import socket
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from pipet import events, net
from pipet.pet.engine import PetEngine
from pipet.pet.sources import CommandLog, parse_line


class FakeNmcli:
    """Answers the nmcli commands net.py runs, and records them."""

    def __init__(self, saved=(), active=(), add_ok=True):
        self.saved = list(saved)          # (name, uuid, ssid)
        self.active = list(active)        # (name, device)
        self.add_ok = add_ok
        self.calls = []

    def __call__(self, *cmd, check=False):
        self.calls.append(cmd)
        out, code = "", 0
        if cmd[:5] == ("nmcli", "-t", "-f", "NAME,UUID,TYPE,ACTIVE", "connection"):
            out = "".join(f"{n}:{u}:802-11-wireless:no\n" for n, u, _ in self.saved)
        elif cmd[:2] == ("nmcli", "-g"):
            out = next((s for n, u, s in self.saved if cmd[-1] in (n, u)), "") + "\n"
        elif cmd[:5] == ("nmcli", "-t", "-f", "NAME,DEVICE", "connection"):
            out = "".join(f"{n}:{d}\n" for n, d in self.active)
        elif cmd[1:4] == ("connection", "add", "type"):
            code = 0 if self.add_ok else 4
        elif cmd[:2] == ("ip", "-4"):
            out = "3: wlan0    inet 192.168.1.42/24 brd 192.168.1.255 scope global wlan0\n"
        return subprocess.CompletedProcess(cmd, code, out, "")

    def deleted(self):
        return [c[-1] for c in self.calls if c[1:3] == ("connection", "delete")]


class Wifi(unittest.TestCase):
    def use(self, fake):
        patch = mock.patch.object(net, "_run", fake)
        patch.start()
        self.addCleanup(patch.stop)
        return fake

    def test_screen_shows_the_network_name_not_the_connection_name(self):
        # Raspberry Pi Imager saves your Wi-Fi as a connection called "preconfigured"
        self.use(FakeNmcli(saved=[("preconfigured", "u-1", "HomeWifi")],
                           active=[("preconfigured", "wlan0")]))
        self.assertEqual(net.status().wifi, "HomeWifi")
        self.assertEqual([n.ssid for n in net.saved_networks()], ["HomeWifi"])

    def test_hotspot_is_called_hotspot(self):
        self.use(FakeNmcli(active=[("pi-pet-hotspot", "wlan0")]))
        self.assertEqual(net.status().wifi, "hotspot")

    def test_password_typo_changes_nothing(self):
        fake = self.use(FakeNmcli(saved=[("HomeWifi", "u-1", "HomeWifi")]))
        for bad in ("short", "x" * 64, "y" * 70):
            self.assertIsNotNone(net.password_problem(bad), bad)
            self.assertFalse(net.add_network("HomeWifi", bad))
        self.assertEqual(fake.deleted(), [], "a working network was deleted")
        for good in ("", "12345678", "a" * 63, "0123456789abcdef" * 4):
            self.assertIsNone(net.password_problem(good), good)

    def test_replacing_a_network_adds_first_then_removes_the_old_one(self):
        fake = self.use(FakeNmcli(saved=[("preconfigured", "u-1", "HomeWifi")]))
        self.assertTrue(net.add_network("HomeWifi", "new-password"))
        adds = [i for i, c in enumerate(fake.calls) if c[1:3] == ("connection", "add")]
        dels = [i for i, c in enumerate(fake.calls) if c[1:3] == ("connection", "delete")]
        self.assertTrue(adds and dels and adds[0] < dels[0])
        self.assertEqual(fake.deleted(), ["u-1"], "old one removed by its unique id")

    def test_failed_add_keeps_the_old_network(self):
        fake = self.use(FakeNmcli(saved=[("HomeWifi", "u-1", "HomeWifi")], add_ok=False))
        self.assertFalse(net.add_network("HomeWifi", "valid-password"))
        self.assertEqual(fake.deleted(), [])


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
        log.write_text(f"nan\t0\t\tls\n1e20\t0\t\tpwd\n{time.time():.0f}\t0\t\twhoami\n")
        e = self.engine()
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


class Shutdown(unittest.TestCase):
    def test_shutdown_works_when_mpd_is_broken(self):
        from tests.test_usability import new_app
        app = new_app()
        with mock.patch.object(app.player, "pause", side_effect=ConnectionError("mpd down")), \
             mock.patch.object(app.sys, "poweroff") as off:
            app.shutdown()
            off.assert_called_once()
            self.assertEqual(app.message[0], "Goodbye")
            app.final_since = None
            app.sleep_at = time.monotonic() - 1                   # sleep timer fires, MPD down
            app.on_tick()                                         # must not raise


if __name__ == "__main__":
    unittest.main()
