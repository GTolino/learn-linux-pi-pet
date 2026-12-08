"""What's in the menu, and what each item does.

    Now playing        the big music screen
    Library ›          Shuffle everything / artist › album
    Playlists ›
    Previous track
    Playback ›         Shuffle, Repeat, Volume ›, Sleep timer ›
    Pet ›              Stats, Learned commands ›, What to try next, Achievements ›
    System ›           Pi health, Battery, IP address, Network, Rescan music, Reboot ›
    Shut down ›

Each list is one method below, each screen of text is a show_... method. Add an
item: put an Item in the right list. Its action returns what the menu does next
(STAY, BACK, CLOSE, or NONE when it showed a message itself): see menu.py.
"""
from typing import Callable, List, Optional

from pipet import config
from pipet.pet import achievements, model, mood
from pipet.ui import render
from pipet.ui.menu import BACK, CLOSE, NONE, STAY, Item, confirm

UNKNOWN_ARTIST = "Unknown artist"     # songs with no artist tag (MPD calls it "")
UNKNOWN_ALBUM = "Unknown album"


def then(action: Callable[[], object], result: Optional[str]) -> Callable[[], Optional[str]]:
    """An item action that runs `action`, then tells the menu `result`."""
    def run() -> Optional[str]:
        action()
        return result
    return run


def info(*lines: str) -> List[Item]:
    """Rows that only show text: selecting any of them goes back."""
    return [Item(line, action=lambda: BACK) for line in lines]


class MenuTree:
    def __init__(self, app):
        self.app = app                     # the screen: its player, system, pet and messages

    @property
    def player(self):
        return self.app.player

    def root(self) -> List[Item]:
        return [
            Item("Now playing", action=self.show_now_playing),
            Item("Library", children=self.library),
            Item("Playlists", children=self.playlists),
            Item("Previous track", action=then(self.player.previous, CLOSE)),
            Item("Playback", children=self.playback),
            Item("Pet", children=self.pet),
            Item("System", children=self.system),
            Item("Shut down", children=confirm("Yes, shut down", self.shutdown)),
        ]

    def show_now_playing(self) -> Optional[str]:
        self.app.view = "music"
        return CLOSE

    # --- music ---------------------------------------------------------------------
    def library(self) -> List[Item]:
        artists = self.player.artists()
        if not artists:
            return info("No music found", "Copy songs to ~/Music", "then: System > Rescan")
        items = [Item("Shuffle everything", action=then(self.player.play_everything, CLOSE))]
        items += [Item(a or UNKNOWN_ARTIST, children=lambda a=a: self.albums(a)) for a in artists]
        return items

    def albums(self, artist: str) -> List[Item]:
        items = [Item("All songs", action=then(lambda: self.player.play_artist(artist), CLOSE))]
        items += [Item(al or UNKNOWN_ALBUM,
                       action=then(lambda al=al: self.player.play_album(artist, al), CLOSE))
                  for al in self.player.albums(artist)]
        return items

    def playlists(self) -> List[Item]:
        names = self.player.playlists()
        if not names:
            return info("No playlists yet", "Make one: mpc save <name>")
        return [Item(n, action=then(lambda n=n: self.player.play_playlist(n), CLOSE)) for n in names]

    def playback(self) -> List[Item]:
        status = self.app.status
        return [
            Item(lambda: f"Shuffle: {'on' if status().shuffle else 'off'}",
                 action=then(lambda: self.player.set_shuffle(not status().shuffle), STAY)),
            Item(lambda: f"Repeat: {'on' if status().repeat else 'off'}",
                 action=then(lambda: self.player.set_repeat(not status().repeat), STAY)),
            Item(lambda: f"Volume: {status().volume}%", children=self.volume,
                 start_at=lambda kids: min(len(kids) - 1, max(0, round(status().volume / 10) - 1))),
            Item(self._sleep_timer_label, children=self.sleep_timer),
        ]

    def volume(self) -> List[Item]:
        return [Item(f"{v}%", action=then(lambda v=v: self.player.set_volume(v), BACK))
                for v in range(10, 101, 10)]

    def _sleep_timer_label(self) -> str:
        left = self.app.sleep_minutes_left()
        return f"Sleep timer: {left}m" if left else "Sleep timer: off"

    def sleep_timer(self) -> List[Item]:
        return [Item("Off" if m == 0 else f"{m} minutes",
                     action=then(lambda m=m: self.app.set_sleep_timer(m), BACK))
                for m in (0, 15, 30, 45, 60, 90)]

    # --- the pet -------------------------------------------------------------------
    def pet(self) -> List[Item]:
        return [
            Item("Stats", action=self.show_pet_stats),
            Item("Learned commands", children=self.learned),
            Item("What to try next", action=self.show_cravings),
            Item("Achievements", children=self.badges),
        ]

    def show_pet_stats(self) -> Optional[str]:
        engine = self.app.engine
        st, lvl = engine.state, engine.level
        nxt = model.xp_to_next(st, engine.rules)
        days = int((self.app.clock() - st.born) // 86400) if st.born else 0
        bars = " · ".join(f"{label.title()} {value:.0f}%" for label, value in engine.stat_bars())
        self.app.show_message(f"{st.name} · LV {lvl}", [
            f"*{bars}",
            f"XP {st.xp}" + (f" · {nxt} to LV {lvl + 1}" if nxt else " · max level!"),
            f"{len(st.known)} commands · {len(st.achievements)} badges",
            f"Age {days} day{'s' if days != 1 else ''}",
        ])
        return NONE

    def learned(self) -> List[Item]:
        known = sorted(self.app.engine.state.known.items(), key=lambda kv: -kv[1]["count"])
        if not known:
            return info("None yet!", "Open a terminal and type", "ls  (then Enter)")
        return info(*(f"{name}  ×{data['count']}" for name, data in known))

    def show_cravings(self) -> Optional[str]:
        crave = self.app.engine.cravings(limit=1)
        if not crave:
            self.app.show_message("Try next", ["*Tasted everything here!", "Level up to unlock more.",
                                               "Edit pipet/pet/curriculum.toml", "to add your own."])
        else:
            c = crave[0]
            self.app.show_message("Try next", [f"*{c['name']}", c["hint"], f"try: {c['try']}",
                                               "more ideas: pet tips"])
        return NONE

    def badges(self) -> List[Item]:
        got = self.app.engine.state.achievements
        return info(*(("[x] " if a.key in got else "[ ] ") + a.title for a in achievements.ACHIEVEMENTS))

    # --- the Pi --------------------------------------------------------------------
    def system(self) -> List[Item]:
        return [
            Item("Pi health", action=self.show_health),
            Item("Battery", action=self.show_battery),
            Item("IP address", action=self.show_address),
            Item("Network", action=self.show_network),
            Item("Rescan music folder", action=self.rescan),
            Item("Reboot", children=confirm("Yes, reboot", self.reboot)),
        ]

    def show_health(self) -> Optional[str]:
        self.app.refresh_sensors()
        v = self.app.vitals
        if v is None:
            self.app.show_message("Pi health", ["Could not read the Pi's health"])
            return NONE
        temp = f"{v.temp_c:.0f}°C" if v.temp_c is not None else "?°C"
        cpu = f"CPU {v.cpu_pct:.0f}%" if v.cpu_pct is not None else f"load {v.load1}"
        self.app.show_message("Pi health", [
            f"*{temp} · {cpu} · {v.procs} processes",
            f"Memory free: {v.mem_avail_pct:.0f}%" if v.mem_avail_pct is not None else "Memory: ?",
            f"SD card used: {v.disk_used_pct:.0f}%" if v.disk_used_pct is not None else "SD card: ?",
            f"Power {'LOW!' if v.undervoltage else 'OK'} · up {render.short_uptime(v.uptime_s)}",
        ])
        return NONE

    def show_battery(self) -> Optional[str]:
        self.app.refresh_sensors()
        b = self.app.battery
        if b is None:
            lines = ["*Battery unknown", "Is pisugar-server running?", "systemctl status pisugar-server"]
        else:
            lines = [f"*{b.percent}%", "Charging (cable plugged in)" if b.plugged else "On battery",
                     "Web page: http://<ip>:8421"]
        self.app.show_message("Battery", lines)
        return NONE

    def show_address(self) -> Optional[str]:
        """How to reach the Pi from a laptop with SSH. It only reads the address."""
        try:
            addrs, host = self.app.sys.addresses(), self.app.sys.hostname()
        except Exception:
            addrs, host = [], "pi-pet"
        names = {"wlan0": "Wi-Fi", "eth0": "Cable"}
        lines = [f"*ssh {config.PET_USER}@{host}.local"]
        lines += [f"{names.get(iface, iface)}: {ip}" for iface, ip in addrs[:2]]
        lines.append(f"or: ssh {config.PET_USER}@{addrs[0][1]}" if addrs else "Not on a network right now")
        self.app.show_message("IP address", lines)
        return NONE

    def show_network(self) -> Optional[str]:
        """The three numbers for the router lesson (Mission 15): the Pi's Wi-Fi address,
        the router's address, the Pi's Wi-Fi MAC address. It only reads them."""
        try:
            wifi = mood.wifi_address(self.app.sys.addresses())
            router, mac = self.app.sys.router(), self.app.sys.mac("wlan0")
        except Exception:
            wifi = router = mac = None
        self.app.show_message("Network", [
            f"*Wi-Fi: {wifi}" if wifi else "*Wi-Fi: not connected",
            f"Router: {router}" if router else "Router: none found",
            f"MAC: {mac}" if mac else "MAC: no Wi-Fi chip?",
            "More: Mission 15",
        ])
        return NONE

    def rescan(self) -> Optional[str]:
        self.player.rescan()
        self.app.show_message("Library", ["*Rescanning ~/Music", "New songs appear in",
                                          "Library in a few seconds."])
        return NONE

    def reboot(self) -> Optional[str]:
        self.app.finish("Reboot", ["*Restarting...", "Back in about a minute."])
        self.app.sys.reboot()
        return NONE

    def shutdown(self) -> Optional[str]:
        self.app.pause_music()            # MPD being broken must never block shutting down
        self.app.finish("Goodbye", ["*Shutting down...", "Wait 15 seconds, then it is",
                                    "safe to switch off."])
        self.app.sys.poweroff()
        return NONE
