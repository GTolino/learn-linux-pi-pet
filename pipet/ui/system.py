"""Everything the screen needs from the rest of the Pi, in one object.

RealSystem  -> the actual Pi (battery, health, IP address, power)
DemoSystem  -> made-up answers, so the screen runs on a laptop

The screen code can't tell the difference, which is how `pet preview` and the
tests work without a Pi.
"""
import socket
import subprocess
from typing import List, Optional, Tuple

from pipet import pisugar
from pipet.pet.sources import Vitals, VitalsReader
from pipet.pisugar import Battery


def ip_addresses() -> List[Tuple[str, str]]:
    """The Pi's addresses on the network, like `hostname -I`: [("wlan0", "192.168.1.42")].

    Only reads them (with `ip`); it never changes any network setting.
    """
    try:
        out = subprocess.run(["ip", "-4", "-o", "addr", "show", "scope", "global"],
                             capture_output=True, text=True, timeout=3).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    found = []
    for line in out.splitlines():
        # "3: wlan0    inet 192.168.1.42/24 brd 192.168.1.255 scope global dynamic wlan0"
        parts = line.split()
        if len(parts) >= 4 and parts[2] == "inet":
            found.append((parts[1], parts[3].split("/")[0]))
    return found


class RealSystem:
    def __init__(self, uid: Optional[int] = None):
        self.reader = VitalsReader(uid=uid)

    def battery(self) -> Optional[Battery]: return pisugar.battery()
    def vitals(self, battery: Optional[Battery] = None) -> Vitals: return self.reader.read(battery)
    def addresses(self) -> List[Tuple[str, str]]: return ip_addresses()
    def hostname(self) -> str: return socket.gethostname()
    def reboot(self) -> None: subprocess.run(["systemctl", "reboot"], check=False)
    def poweroff(self) -> None: subprocess.run(["systemctl", "poweroff"], check=False)


class DemoSystem:
    def __init__(self):
        self.batt = Battery(78, False)
        self.health = Vitals(temp_c=48.2, cpu_pct=12, load1=0.4, mem_avail_pct=63,
                             disk_used_pct=41, procs=112, uptime_s=3 * 3600 + 720)
        self.ips = [("wlan0", "192.168.1.42")]

    def battery(self): return self.batt
    def vitals(self, battery=None):
        v = self.health
        v.battery = battery.percent if battery else None
        v.charging = bool(battery and battery.plugged)
        return v
    def addresses(self): return self.ips
    def hostname(self): return "pi-pet"
    def reboot(self): pass
    def poweroff(self): pass
