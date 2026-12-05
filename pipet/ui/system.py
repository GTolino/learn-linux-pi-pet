"""Everything the screen needs from the rest of the Pi, in one object.

RealSystem  -> the actual Pi (battery, Wi-Fi, health, power)
DemoSystem  -> made-up answers, so the screen runs on a laptop

The screen code can't tell the difference, which is how `pet preview` and the
tests work without a Pi.
"""
import subprocess
from typing import List, Optional

from pipet import net, pisugar
from pipet.net import NetStatus, SavedNetwork
from pipet.pet.sources import Vitals, VitalsReader
from pipet.pisugar import Battery


class RealSystem:
    def __init__(self, uid: Optional[int] = None):
        self.reader = VitalsReader(uid=uid)

    def battery(self) -> Optional[Battery]: return pisugar.battery()
    def vitals(self, battery: Optional[Battery] = None) -> Vitals: return self.reader.read(battery)
    def network(self) -> NetStatus: return net.status()
    def saved_networks(self) -> List[SavedNetwork]: return net.saved_networks()
    def connect(self, name: str) -> bool: return net.connect(name)
    def start_hotspot(self) -> bool: return net.start_hotspot()
    def reboot(self) -> None: subprocess.run(["systemctl", "reboot"], check=False)
    def poweroff(self) -> None: subprocess.run(["systemctl", "poweroff"], check=False)


class DemoSystem:
    def __init__(self):
        self.batt = Battery(78, False)
        self.health = Vitals(temp_c=48.2, cpu_pct=12, load1=0.4, mem_avail_pct=63,
                             disk_used_pct=41, procs=112, uptime_s=3 * 3600 + 720)
        self.net = NetStatus("HomeWifi", "192.168.1.42", None)
        self.nets = [SavedNetwork("HomeWifi", "HomeWifi", True),
                     SavedNetwork("Grandma", "Grandma", False)]

    def battery(self): return self.batt
    def vitals(self, battery=None):
        v = self.health
        v.battery = battery.percent if battery else None
        v.charging = bool(battery and battery.plugged)
        return v
    def network(self): return self.net
    def saved_networks(self): return self.nets
    def connect(self, name): return True
    def start_hotspot(self):
        self.net = NetStatus("hotspot", "10.42.0.1", None, "kiwi-orbit-42")
        return True
    def reboot(self): pass
    def poweroff(self): pass
