"""The e-ink screen: the program behind pet-screen.service.

It waits for things to happen and redraws the screen:

    a button press          ("single" / "double" / "long", from the PiSugar)
    a request from `pet`    ("cmd:name Mochi", "cmd:revive kiwi-42")
    MPD says something changed (new song, paused, volume...)
    a new line in commands.log (you ran a command!)
    a timer, once a minute  (check the Pi's health, time passes for the pet)

What the button does:

                       single tap      double tap     long press
    Pet / Now playing  play / pause    next track     open menu
    Menu               move down       select         back
    Message            back            back           back

The menu tree (built in root_items() and friends):

    Now playing        the big music screen
    Library ›          Shuffle everything / artist › album
    Playlists ›
    Previous track
    Playback ›         Shuffle, Repeat, Volume ›, Sleep timer ›
    Pet ›              Stats, Learned commands ›, What to try next, Achievements ›
    Network ›          Status & IP, Saved networks ›, Start hotspot, Add a network
    System ›           Pi health, Battery, Rescan music, Reboot ›
    Shut down ›
"""
import queue
import threading
import time
from typing import Callable, List, Optional

from pipet import config, events
from pipet.pet import model
from pipet.ui import render
from pipet.ui.menu import BACK, CLOSE, NONE, STAY, Item, Menu, confirm
from pipet.ui.player import PlayerState


def do(*_):
    """Lets a lambda run something and then return a menu result: lambda: do(x(), CLOSE)."""
    return _[-1]


class App:
    def __init__(self, display, player, system, engine, clock: Callable[[], float] = time.time):
        self.display = display
        self.player = player
        self.sys = system
        self.engine = engine
        self.clock = clock
        self.q: "queue.Queue" = queue.Queue()
        self.menu = Menu()
        self.view = "pet"                        # "pet" or "music" when no menu is open
        self.message: Optional[tuple] = None     # (title, lines, footer)
        self.battery = None
        self.vitals = None
        self.netstat = None
        self.sleep_at: Optional[float] = None    # sleep timer deadline (time.monotonic)
        self.last_press = time.monotonic()
        self.last_draw = 0.0
        self.last_image: Optional[bytes] = None
        self.running = True
        # Set when shutting down / rebooting: the last picture must stay on the
        # e-ink (it keeps showing after power-off), so buttons are ignored.
        self.final_since: Optional[float] = None

    # --- helpers ------------------------------------------------------------
    def status(self) -> PlayerState:
        try:
            return self.player.status()
        except Exception:
            return PlayerState()

    def refresh_sensors(self) -> None:
        try:
            self.battery = self.sys.battery()
        except Exception:
            self.battery = None
        try:
            self.vitals = self.sys.vitals(self.battery)
        except Exception:
            self.vitals = None
        try:
            self.netstat = self.sys.network()
        except Exception:
            self.netstat = None

    def wifi_label(self) -> str:
        n = self.netstat
        if n is None:
            return ""
        if n.wifi == "off":
            return "cable" if n.eth_ip else "offline"
        return n.wifi

    def sleep_minutes_left(self) -> Optional[int]:
        if self.sleep_at is None:
            return None
        return max(1, round((self.sleep_at - time.monotonic()) / 60))

    def show_message(self, title: str, lines: List[str], footer: str = "any button: back") -> None:
        """A screen of text (max 4 lines; start a line with * for bold)."""
        self.message = (title, lines[:4], footer)

    # --- drawing ------------------------------------------------------------
    def render(self):
        if self.message:
            title, lines, footer = self.message
            return render.message(title, lines, self.battery, footer)
        if self.menu.open:
            return render.menu(*self.menu.view(), self.battery)
        if self.view == "music":
            return render.now_playing(self.status(), self.battery, self.wifi_label(),
                                      self.sleep_minutes_left())
        st = self.engine.state
        playing = self.status()
        m = self.engine.mood(self.clock(), self.vitals, playing.state == "play")
        return render.pet_home(m.face, m.speech, st.name, self.engine.level, st.food, st.fun,
                               len(st.known), self.vitals, self.battery, playing)

    def draw(self, name: str = "") -> None:
        img = self.render()
        data = img.tobytes()
        if data != self.last_image or name:   # e-ink is slow: skip identical frames
            self.display.show(img, name)
            self.last_image = data
        self.last_draw = time.monotonic()

    def finish(self, title: str, lines: List[str]) -> None:
        """Last screen before the device goes away. Buttons are ignored from now on."""
        self.menu.close()
        self.show_message(title, lines, footer="")
        self.final_since = time.monotonic()
        self.draw()

    def busy(self, title: str, line: str) -> None:
        """Show a 'please wait' screen right now, before something slow."""
        self.show_message(title, [f"*{line}"], footer="")
        self.draw()

    # --- buttons ------------------------------------------------------------
    def press(self, gesture: str) -> None:
        if self.final_since:
            return
        self.last_press = time.monotonic()
        self.engine.activity(self.clock())
        try:
            if self.message:
                self.message = None
            elif self.menu.open:
                {"single": self.menu.down, "double": self.menu.select, "long": self.menu.back}[gesture]()
            elif gesture == "single":
                self.player.toggle()
            elif gesture == "double":
                self.player.next()
            elif gesture == "long":
                self.menu.start("Menu", self.root_items())
        except KeyError:
            pass
        except Exception as e:   # MPD not running, etc.: say so instead of crashing
            self.menu.close()
            self.show_message("Oops", ["*Something went wrong:", str(e)[:80],
                                       "journalctl -u pet-screen"])

    def handle_request(self, text: str) -> None:
        """From the `pet` command: name the pet, revive it..."""
        self.engine.request(text, self.clock())
        self.engine.save()

    # --- the menu tree --------------------------------------------------------
    def root_items(self) -> List[Item]:
        return [
            Item("Now playing", action=self.show_now_playing),
            Item("Library", children=self.library_items),
            Item("Playlists", children=self.playlist_items),
            Item("Previous track", action=lambda: do(self.player.previous(), CLOSE)),
            Item("Playback", children=self.playback_items),
            Item("Pet", children=self.pet_items),
            Item("Network", children=self.network_items),
            Item("System", children=self.system_items),
            Item("Shut down", children=confirm("Yes, shut down", self.shutdown)),
        ]

    def show_now_playing(self):
        self.view = "music"
        return CLOSE

    # Music ----------------------------------------------------------------------
    def library_items(self) -> List[Item]:
        artists = self.player.artists()
        if not artists:
            return [Item("No music found", action=lambda: BACK),
                    Item("Copy songs to ~/Music", action=lambda: BACK),
                    Item("then: System > Rescan", action=lambda: BACK)]
        items = [Item("Shuffle everything", action=lambda: do(self.player.play_everything(), CLOSE))]
        for a in artists:
            items.append(Item(a, children=lambda a=a: self.album_items(a)))
        return items

    def album_items(self, artist: str) -> List[Item]:
        items = [Item("All songs", action=lambda: do(self.player.play_artist(artist), CLOSE))]
        for al in self.player.albums(artist):
            items.append(Item(al, action=lambda al=al: do(self.player.play_album(artist, al), CLOSE)))
        return items

    def playlist_items(self) -> List[Item]:
        names = self.player.playlists()
        if not names:
            return [Item("No playlists yet", action=lambda: BACK),
                    Item("Make one: mpc save <name>", action=lambda: BACK)]
        return [Item(n, action=lambda n=n: do(self.player.play_playlist(n), CLOSE)) for n in names]

    def playback_items(self) -> List[Item]:
        st = self.status
        return [
            Item(lambda: f"Shuffle: {'on' if st().shuffle else 'off'}",
                 action=lambda: do(self.player.set_shuffle(not st().shuffle), STAY)),
            Item(lambda: f"Repeat: {'on' if st().repeat else 'off'}",
                 action=lambda: do(self.player.set_repeat(not st().repeat), STAY)),
            Item(lambda: f"Volume: {st().volume}%", children=self.volume_items,
                 start_at=lambda kids: min(9, max(0, round(st().volume / 10) - 1))),
            Item(lambda: "Sleep timer: " + (f"{self.sleep_minutes_left()}m" if self.sleep_at else "off"),
                 children=self.sleep_items),
        ]

    def volume_items(self) -> List[Item]:
        return [Item(f"{v}%", action=lambda v=v: do(self.player.set_volume(v), BACK))
                for v in range(10, 101, 10)]

    def sleep_items(self) -> List[Item]:
        def set_timer(minutes):
            self.sleep_at = time.monotonic() + minutes * 60 if minutes else None
            return BACK
        return [Item("Off" if m == 0 else f"{m} minutes", action=lambda m=m: set_timer(m))
                for m in (0, 15, 30, 45, 60, 90)]

    # Pet ------------------------------------------------------------------------
    def pet_items(self) -> List[Item]:
        return [
            Item("Stats", action=self.show_pet_stats),
            Item("Learned commands", children=self.learned_items),
            Item("What to try next", action=self.show_cravings),
            Item("Achievements", children=self.achievement_items),
        ]

    def show_pet_stats(self):
        st, rules = self.engine.state, self.engine.rules
        lvl = self.engine.level
        nxt = model.xp_to_next(st, rules)
        days = int((self.clock() - st.born) // 86400) if st.born else 0
        self.show_message(f"{st.name} · LV {lvl}", [
            f"*Food {st.food:.0f}% · Fun {st.fun:.0f}%",
            f"XP {st.xp}" + (f" · {nxt} to LV {lvl + 1}" if nxt else " · max level!"),
            f"{len(st.known)} commands · {len(st.achievements)} badges",
            f"Age {days} day{'s' if days != 1 else ''}",
        ])
        return NONE

    def learned_items(self) -> List[Item]:
        known = sorted(self.engine.state.known.items(), key=lambda kv: -kv[1]["count"])
        if not known:
            return [Item("None yet!", action=lambda: BACK),
                    Item("Open a terminal and type", action=lambda: BACK),
                    Item("ls  (then Enter)", action=lambda: BACK)]
        return [Item(f"{name}  ×{info['count']}", action=lambda: BACK) for name, info in known]

    def show_cravings(self):
        crave = self.engine.cravings(limit=1)
        if not crave:
            self.show_message("Try next", ["*Tasted everything here!", "Level up to unlock more.",
                                           "Edit pipet/pet/curriculum.toml", "to add your own."])
            return NONE
        c = crave[0]
        self.show_message("Try next", [f"*{c['name']}", c["hint"], f"try: {c['try']}",
                                       "more ideas: pet tips"])
        return NONE

    def achievement_items(self) -> List[Item]:
        got = self.engine.state.achievements
        return [Item(("[x] " if key in got else "[ ] ") + title, action=lambda: BACK)
                for key, title in model.ACHIEVEMENTS.items()]

    # Network ----------------------------------------------------------------------
    def network_items(self) -> List[Item]:
        return [
            Item("Status & IP address", action=self.show_network),
            Item("Saved networks", children=self.saved_network_items),
            Item("Start hotspot", action=self.start_hotspot),
            Item("Add a network", action=self.how_to_add_network),
        ]

    def show_network(self):
        self.refresh_sensors()
        n = self.netstat
        if n is None:
            self.show_message("Network", ["Could not read network status"])
            return NONE
        if n.wifi == "hotspot":
            lines = [f"*Hotspot: {config.HOTSPOT_SSID}", f"Password: {n.hotspot_password}"]
        else:
            lines = [f"*Wi-Fi: {n.wifi}", f"Wi-Fi IP: {n.wifi_ip or '-'}"]
        if n.eth_ip or n.wifi == "off":
            lines.append(f"Cable IP: {n.eth_ip or '-'}")
        ip = n.wifi_ip or n.eth_ip
        if ip:
            lines.append(f"ssh {config.PET_USER}@{ip}")
        self.show_message("Network", lines)
        return NONE

    def saved_network_items(self) -> List[Item]:
        nets = self.sys.saved_networks()
        if not nets:
            return [Item("None saved yet", action=self.how_to_add_network)]
        return [Item(("• " if n.active else "  ") + n.ssid, action=lambda n=n: self.join(n))
                for n in nets]

    def join(self, n):
        self.busy("Network", f"Joining {n.ssid}...")
        ok = self.sys.connect(n.name)
        self.refresh_sensors()
        self.show_message("Network", [f"*Joined {n.ssid}" if ok else f"*{n.ssid} not reachable",
                                      f"IP: {self.netstat.wifi_ip}" if ok and self.netstat else
                                      "Out of range, or wrong password?"])
        return NONE

    def start_hotspot(self):
        self.busy("Network", "Starting hotspot...")
        if self.sys.start_hotspot():
            return self.show_network()
        self.show_message("Network", ["*Hotspot failed", "journalctl -u NetworkManager"])
        return NONE

    def how_to_add_network(self):
        self.show_message("Add a network", ["*From a terminal:", "sudo pet wifi add",
                                            "Typing passwords with one", "button would take forever!"])
        return NONE

    # System -----------------------------------------------------------------------
    def system_items(self) -> List[Item]:
        return [
            Item("Pi health", action=self.show_health),
            Item("Battery", action=self.show_battery),
            Item("Rescan music folder", action=self.rescan),
            Item("Reboot", children=confirm("Yes, reboot", self.reboot)),
        ]

    def show_health(self):
        self.refresh_sensors()
        v = self.vitals
        if v is None:
            self.show_message("Pi health", ["Could not read the Pi's health"])
            return NONE
        temp = f"{v.temp_c:.0f}°C" if v.temp_c is not None else "?°C"
        cpu = f"CPU {v.cpu_pct:.0f}%" if v.cpu_pct is not None else f"load {v.load1}"
        self.show_message("Pi health", [
            f"*{temp} · {cpu} · {v.procs} processes",
            f"Memory free: {v.mem_avail_pct:.0f}%" if v.mem_avail_pct is not None else "Memory: ?",
            f"SD card used: {v.disk_used_pct:.0f}%" if v.disk_used_pct is not None else "SD card: ?",
            f"Power {'LOW!' if v.undervoltage else 'OK'} · up {render.short_uptime(v.uptime_s)}",
        ])
        return NONE

    def show_battery(self):
        self.refresh_sensors()
        b = self.battery
        if b is None:
            lines = ["*Battery unknown", "Is pisugar-server running?", "systemctl status pisugar-server"]
        else:
            lines = [f"*{b.percent}%", "Charging (cable plugged in)" if b.plugged else "On battery",
                     "Web page: http://<ip>:8421"]
        self.show_message("Battery", lines)
        return NONE

    def rescan(self):
        self.player.rescan()
        self.show_message("Library", ["*Rescanning ~/Music", "New songs appear in", "Library in a few seconds."])
        return NONE

    def reboot(self):
        self.finish("Reboot", ["*Restarting...", "Back in about a minute."])
        self.sys.reboot()
        return NONE

    def pause_music(self) -> None:
        """Pause if MPD is there. If it isn't, there's nothing to pause: carry on."""
        try:
            self.player.pause()
        except Exception:
            pass

    def shutdown(self):
        self.pause_music()            # MPD being broken must never block shutting down
        self.finish("Goodbye", ["*Shutting down...", "Wait 15 seconds, then it is", "safe to switch off."])
        self.sys.poweroff()
        return NONE

    # --- time passing ------------------------------------------------------------
    def on_tick(self) -> None:
        mono = time.monotonic()
        if self.final_since:
            # Still here 90 s after "Goodbye"? Then it didn't happen: unlock the buttons.
            if mono - self.final_since > 90:
                self.final_since = None
                self.show_message("Hmm", ["*That didn't work.", "journalctl -u pet-screen",
                                          "or try again."])
            return
        if self.sleep_at and mono >= self.sleep_at:
            self.sleep_at = None
            self.pause_music()
        if mono - self.last_press >= config.MENU_TIMEOUT:
            self.menu.close()
            self.message = None
            self.view = "pet"
        self.refresh_sensors()
        playing = self.status().state == "play"
        new_programs = self.vitals.new_programs if self.vitals else 0
        self.engine.tick(self.clock(), playing, new_programs)
        self.engine.save()

    def run(self) -> None:
        listener = events.Listener()

        def listen():
            while self.running:
                try:
                    self.q.put(("socket", listener.receive()))
                except OSError:          # socket closed: we're shutting down
                    return

        threading.Thread(target=listen, daemon=True, name="buttons").start()
        self.player.watch(lambda: self.q.put(("mpd", None)))
        self.on_tick()
        self.draw()
        next_tick = time.monotonic() + config.TICK
        pending = False
        try:
            while self.running:
                try:
                    kind, value = self.q.get(timeout=2.0)
                except queue.Empty:
                    kind, value = None, None
                now_draw = False
                if kind == "socket":
                    if value.startswith("cmd:"):
                        self.handle_request(value[4:])
                        pending = True
                    else:
                        self.press(value)
                        now_draw = True                    # buttons must feel instant
                elif kind == "mpd":
                    pending = True
                if self.engine.poll():                     # she ran commands!
                    self.engine.save()
                    if not self.menu.open and not self.message:
                        self.view = "pet"                  # let her see it react
                    pending = True
                if time.monotonic() >= next_tick:
                    self.on_tick()
                    next_tick = time.monotonic() + config.TICK
                    pending = True
                if now_draw or (pending and time.monotonic() - self.last_draw >= config.MIN_REDRAW_GAP):
                    self.draw()
                    pending = False
        finally:
            self.engine.save()
            listener.close()
            self.display.close()
