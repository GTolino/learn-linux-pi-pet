"""Battery info: PiSugar chip -> pisugar-server (port 8423) -> pipet/pisugar.py -> screen."""
import time
import unittest
from unittest import mock

from pipet import config, pisugar
from tests.fakes import FakePiSugar, free_port


class Battery(unittest.TestCase):
    def use(self, fake):
        self.addCleanup(fake.stop)
        patch = mock.patch.object(config, "PISUGAR_PORT", fake.port)
        patch.start()
        self.addCleanup(patch.stop)
        pisugar._PLUGGED_COMMANDS[:] = ["get battery_power_plugged", "get battery_charging"]
        return fake

    def test_new_model(self):
        self.use(FakePiSugar(percent=87.42, plugged=True, new_model=True))
        self.assertEqual(pisugar.battery(), pisugar.Battery(87, True))

    def test_pisugar_2_pro_falls_back_to_battery_charging(self):
        fake = self.use(FakePiSugar(percent=64.6, plugged=True, new_model=False))
        self.assertEqual(pisugar.battery(), pisugar.Battery(65, True))
        fake.received.clear()
        pisugar.battery()
        # second time it goes straight to the command that works
        self.assertEqual(fake.received, ["get battery", "get battery_charging"])

    def test_silent_server_only_costs_one_timeout(self):
        self.use(FakePiSugar(percent=50, plugged=False, silent_unknown=True))
        t = time.monotonic()
        self.assertEqual(pisugar.battery(), pisugar.Battery(50, False))
        first = time.monotonic() - t
        t = time.monotonic()
        pisugar.battery()
        self.assertLess(time.monotonic() - t, 0.5, "should remember the working command")
        self.assertLess(first, 2.5)

    def test_server_down_means_unknown_not_crash(self):
        with mock.patch.object(config, "PISUGAR_PORT", free_port()):
            self.assertIsNone(pisugar.battery())

    def test_button_setup(self):
        fake = self.use(FakePiSugar(accepts_set_prefix=False))
        self.assertTrue(pisugar.setup_buttons("/usr/local/bin/pet"))
        for g in ("single", "double", "long"):
            self.assertEqual(fake.settings[("set_button_enable", g)], "1")
            self.assertEqual(fake.settings[("set_button_shell", g)], f"/usr/local/bin/pet button {g}")
        self.assertEqual(fake.settings["safe_shutdown_level"], "5")
        self.assertEqual(fake.settings["safe_shutdown_delay"], "30")


if __name__ == "__main__":
    unittest.main()
