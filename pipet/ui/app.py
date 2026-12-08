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

What's in the menu is in menu_tree.py; how each screen looks is in render.py.
"""
import queue
import threading
import time
import traceback
from typing import Callable, List, Optional

from pipet import config, events
from pipet.pet import mood
from pipet.ui import render
from pipet.ui.menu import Menu
from pipet.ui.menu_tree import MenuTree
from pipet.ui.player import PlayerState

GESTURES = ("single", "double", "long")
FINAL_SCREEN_TIMEOUT = 90       # "Goodbye" still up after this long? The shutdown didn't happen.


class App:
    def __init__(self, display, player, system, engine, clock: Callable[[], float] = time.time):
        self.display = display
        self.player = player
        self.sys = system
        self.engine = engine
        self.clock = clock                       # the pet's time (fake in tests and previews)
        self.q: "queue.Queue" = queue.Queue()
        self.menu = Menu()
        self.tree = MenuTree(self)
        self.view = "pet"                        # "pet" or "music" when no menu is open
        self.message: Optional[tuple] = None     # (title, lines, footer)
        self.battery = None
        self.vitals = None
        self.addresses = []          # the Pi's network addresses, read only while it's an egg
        self.sleep_at: Optional[float] = None    # sleep timer deadline (time.monotonic)
        self.last_press = time.monotonic()
        self.last_draw = 0.0
        self.last_image: Optional[bytes] = None
        self.running = True
        # Set when shutting down / rebooting: the last picture must stay on the
        # e-ink (it keeps showing after power-off), so buttons are ignored.
        self.final_since: Optional[float] = None

    # --- reading the world ----------------------------------------------------------
    def status(self) -> PlayerState:
        """What MPD is doing, or "stopped" if it isn't answering."""
        try:
            return self.player.status()
        except Exception:
            return PlayerState()

    def music_playing(self) -> bool:
        return self.status().state == "play"

    def refresh_sensors(self) -> None:
        """Read the battery and the Pi's health (None if they can't be read)."""
        try:
            self.battery = self.sys.battery()
        except Exception:
            self.battery = None
        try:
            self.vitals = self.sys.vitals(self.battery)
        except Exception:
            self.vitals = None
        try:                         # the egg shows how to connect (reading it, never changing it)
            self.addresses = [] if self.engine.state.hatched else self.sys.addresses()
        except Exception:
            self.addresses = []

    # --- things the menu uses ---------------------------------------------------------
    def show_message(self, title: str, lines: List[str], footer: str = "any button: back") -> None:
        """A screen of text (max 4 lines; start a line with * for bold)."""
        self.message = (title, lines[:4], footer)

    def finish(self, title: str, lines: List[str]) -> None:
        """Last screen before the device goes away. Buttons are ignored from now on."""
        self.menu.close()
        self.show_message(title, lines, footer="")
        self.final_since = time.monotonic()
        self.draw()

    def set_sleep_timer(self, minutes: int) -> None:
        """Pause the music in this many minutes (0: switch the timer off)."""
        self.sleep_at = time.monotonic() + minutes * 60 if minutes else None

    def sleep_minutes_left(self) -> Optional[int]:
        if self.sleep_at is None:
            return None
        return max(1, round((self.sleep_at - time.monotonic()) / 60))

    def pause_music(self) -> None:
        """Pause if MPD is there. If it isn't, there's nothing to pause: carry on."""
        try:
            self.player.pause()
        except Exception:
            pass

    # --- drawing ------------------------------------------------------------------------
    def render(self):
        """The picture for whatever is showing: a message, the menu, music or the pet."""
        if self.message:
            title, lines, footer = self.message
            return render.message(title, lines, self.battery, footer)
        if self.menu.open:
            return render.menu(*self.menu.view(), self.battery)
        if self.view == "music":
            return render.now_playing(self.status(), self.battery, self.sleep_minutes_left())
        return self.render_pet()

    def render_pet(self):
        st, playing = self.engine.state, self.status()
        m = self.engine.mood(self.clock(), self.vitals, playing.state == "play", self.addresses)
        name, lvl = (st.name, self.engine.level) if st.hatched else ("Egg", None)
        return render.pet_home(m.face, m.speech, name, lvl, self.engine.stat_bars(),
                               len(st.known), self.vitals, self.battery, playing, banner=m.banner)

    def draw(self, name: str = "") -> None:
        """Put the picture on the screen, unless it's the same as last time (e-ink is slow)."""
        img = self.render()
        data = img.tobytes()
        if data != self.last_image or name:
            self.display.show(img, name)
            self.last_image = data
        self.last_draw = time.monotonic()

    # --- buttons and requests ------------------------------------------------------------
    def press(self, gesture: str) -> None:
        """A button press: close a message, drive the menu, or control the music."""
        if self.final_since or gesture not in GESTURES:
            return
        self.last_press = time.monotonic()
        self.engine.activity(self.clock())
        try:
            if self.message:
                self.message = None
            elif self.menu.open:
                {"single": self.menu.down, "double": self.menu.select, "long": self.menu.back}[gesture]()
            else:
                self._press_at_home(gesture)
        except Exception as e:   # MPD not running, etc.: say so instead of crashing
            traceback.print_exc()              # the details, for journalctl -u pet-screen
            self.menu.close()
            self.show_message("Oops", ["*Something went wrong:", str(e)[:80], "journalctl -u pet-screen"])

    def _press_at_home(self, gesture: str) -> None:
        if gesture == "single":
            self.player.toggle()
        elif gesture == "double":
            self.player.next()
        else:
            self.menu.start("Menu", self.tree.root())

    def handle_request(self, text: str) -> None:
        """From the `pet` command: name the pet, revive it..."""
        self.engine.request(text, self.clock())
        self.engine.save()

    # --- time passing ----------------------------------------------------------------------
    def check_timers(self) -> bool:
        """The quick timers: menu timeout, sleep timer, a shutdown that didn't happen.
        Returns True if the screen needs redrawing."""
        mono = time.monotonic()
        if self.final_since:
            if mono - self.final_since <= FINAL_SCREEN_TIMEOUT:
                return False
            self.final_since = None              # it didn't happen: unlock the buttons
            self.show_message("Hmm", ["*That didn't work.", "journalctl -u pet-screen", "or try again."])
            return True
        if self.sleep_at and mono >= self.sleep_at:
            self.sleep_at = None
            self.pause_music()
        away_from_home = self.menu.open or self.message or self.view != "pet"
        if away_from_home and mono - self.last_press >= config.MENU_TIMEOUT:
            self.menu.close()
            self.message = None
            self.view = "pet"
            return True
        return False

    def on_tick(self) -> None:
        """Once a minute: timers, the Pi's health, time passes for the pet, save it."""
        self.check_timers()
        if self.final_since:
            return
        self.refresh_sensors()
        new_programs = self.vitals.new_programs if self.vitals else 0
        self.engine.tick(self.clock(), self.music_playing(), new_programs)
        self.engine.save()

    # --- the main loop ---------------------------------------------------------------------
    def run(self) -> None:
        """Wait for something to happen, react, redraw. Until the service is stopped."""
        listener = events.Listener()
        self._start_listening(listener)
        self.player.watch(lambda: self.q.put(("mpd", None)))
        self.on_tick()
        self.draw()
        next_tick = time.monotonic() + config.TICK
        pending = False                          # something changed, redraw when allowed
        try:
            while self.running:
                urgent, changed = self._handle_next_event()
                if self._feed_new_commands():
                    changed = True
                if self.check_timers():
                    changed = True
                if time.monotonic() >= next_tick:
                    self.on_tick()
                    next_tick = time.monotonic() + config.TICK
                    changed = True
                pending = pending or changed
                if urgent or (pending and time.monotonic() - self.last_draw >= config.MIN_REDRAW_GAP):
                    self.draw()
                    pending = False
        finally:
            self.engine.save()
            listener.close()
            self.display.close()

    def _start_listening(self, listener: "events.Listener") -> None:
        """Button presses and `pet` requests arrive on a socket: a thread puts them in the queue."""
        def listen():
            while self.running:
                try:
                    self.q.put(("socket", listener.receive()))
                except OSError:
                    if not self.running:
                        return               # socket closed: we're shutting down
                    time.sleep(1)            # a hiccup: keep listening, never go deaf
        threading.Thread(target=listen, daemon=True, name="buttons").start()

    def _handle_next_event(self) -> tuple:
        """Wait up to 2 s for an event and handle it. Returns (redraw now?, something changed?)."""
        try:
            kind, value = self.q.get(timeout=2.0)
        except queue.Empty:
            return False, False
        if kind == "socket" and value.startswith("cmd:"):
            self.handle_request(value[4:])
            return False, True
        if kind == "socket":
            self.press(value)
            return True, True                    # buttons must feel instant
        return False, True                       # MPD: new song, paused, volume...

    def _on_wifi(self) -> bool:
        """Is the Pi on Wi-Fi right now? (Asked only while it's an egg.)"""
        try:
            self.addresses = self.sys.addresses()
        except Exception:
            self.addresses = []
        return mood.wifi_address(self.addresses) is not None

    def _feed_new_commands(self) -> bool:
        """She ran commands? Feed them to the pet, and let her see it react."""
        if not self.engine.poll(on_wifi=self._on_wifi):
            return False
        self.engine.save()
        if not self.menu.open and not self.message:
            self.view = "pet"
        return True
