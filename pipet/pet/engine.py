"""PetEngine: the pet's life, glued together.

    commands.log ──> CommandLog ──> model.apply_command ─┐
    every minute ──────────────> model.tick ─────────────┼──> state.json (its "brain")
    `pet name` / `pet revive` ──> request() ─────────────┘
                                         mood.current() ──> the face on screen

Only this engine writes state.json, so two programs never fight over it.
The `pet` command talks to it through the same socket as the buttons.
"""
import json
import os
import random
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from pipet import config
from pipet.pet import model, mood, rescue
from pipet.pet import missions as missions_mod
from pipet.pet.rules import load_curriculum, load_rules
from pipet.pet.sources import CommandLog
from pipet.pet.state import PetState

MAX_NAME_LENGTH = 12


class PetEngine:
    def __init__(self, state_file: Path = None, log_file: Path = None, rescue_dir: Path = None,
                 rules: dict = None, curriculum: list = None, missions: list = None,
                 owner: Optional[Tuple[int, int]] = None, rng: random.Random = None,
                 now: float = None):
        self.state_file = Path(state_file or config.STATE_FILE)
        self.rescue_dir = Path(rescue_dir or config.RESCUE_DIR)
        self.rules = rules or load_rules()
        self.curriculum = curriculum or load_curriculum()
        self.missions = missions if missions is not None else missions_mod.load_missions()
        self.owner = owner                       # (uid, gid) to give her files to, or None
        self.rng = rng or random.Random()
        self._last_save_error = ""
        now = now if now is not None else time.time()
        log_file = Path(log_file or config.COMMAND_LOG)
        loaded = self.load()
        if loaded:
            self.state = loaded
            self.log = CommandLog(log_file, loaded.log_offset, loaded.log_inode)
        else:
            # A new pet hasn't seen anything yet: start reading at the end of the log,
            # so it doesn't eat every command ever typed for a previous pet.
            self.state = PetState.newborn(self.rules, now)
            self.log = CommandLog.at_end(log_file)
        # Missions already done when the screen starts: no celebration for those.
        self._missions_done = missions_mod.finished(self.state, self.missions)

    # --- the brain file -------------------------------------------------------------
    def load(self) -> Optional[PetState]:
        """The saved pet, or None if there isn't a (readable) one."""
        try:
            return PetState.from_dict(json.loads(self.state_file.read_text()), self.rules)
        except FileNotFoundError:
            return None                           # no brain yet: a brand-new pet
        except (OSError, ValueError, TypeError) as e:
            self._keep_broken_brain(e)
            return None

    def _keep_broken_brain(self, error: Exception) -> None:
        """A broken brain (a typo after editing it by hand?) is never overwritten:
        it's kept next to the new one, so it can be fixed and put back."""
        backup = self.state_file.with_name(f"state.broken-{int(time.time())}.json")
        try:
            os.replace(self.state_file, backup)
            print(f"Couldn't read {self.state_file} ({error}). Kept it as {backup}; "
                  f"starting a new pet.", flush=True)
        except OSError:
            pass

    def save(self) -> bool:
        """Write state.json safely. Returns False (and keeps going) if it can't,
        for example when the SD card is full: the pet lives on in memory."""
        self.state.log_offset, self.state.log_inode = self.log.offset, self.log.inode
        try:
            self._write_atomically(json.dumps(self.state.to_dict(), indent=2, sort_keys=True))
        except OSError as e:
            if str(e) != self._last_save_error:   # say it once, not every minute
                print(f"Couldn't save {self.state_file}: {e}", flush=True)
                self._last_save_error = str(e)
            return False
        self._last_save_error = ""
        return True

    def _write_atomically(self, text: str) -> None:
        """Write a temporary file, make sure it's really on the SD card, then swap it
        in: all-or-nothing, never a half-written brain, even if the power goes."""
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_file.with_suffix(".tmp")
        try:
            with open(tmp, "w") as f:
                f.write(text)
                f.flush()
                os.fsync(f.fileno())
            self._give_to_owner(tmp, self.state_file.parent)
            os.replace(tmp, self.state_file)
        finally:
            if tmp.exists():
                tmp.unlink()

    def _give_to_owner(self, *paths: Path) -> None:
        """The screen runs as root: make files in her home hers."""
        if not self.owner:
            return
        for p in paths:
            try:
                os.chown(p, *self.owner)
            except OSError:
                pass

    # --- things that happen ---------------------------------------------------------
    def poll(self, on_wifi: Callable[[], bool] = lambda: True) -> int:
        """Read new commands from the log and feed them to the pet. Returns how many.

        on_wifi is asked only while it's an egg: an egg hatches only on Wi-Fi.
        """
        commands = self.log.read_new()
        can_hatch = self.state.hatched or (bool(commands) and on_wifi())
        happened = []
        for ev in commands:
            happened += model.apply_command(self.state, ev, self.rules, can_hatch)
        if commands:
            happened += self._celebrate_missions(commands[-1].ts)
            together = mood.merged(happened)
            if together:                 # several things at once: one bubble says them all
                self.state.last_event = {"kind": "combo", "detail": together, "at": happened[-1].at}
        return len(commands)

    def _celebrate_missions(self, now: float) -> List:
        """A mission just got done: say so (last, so it's what the screen shows)."""
        events: List = []
        done = missions_mod.finished(self.state, self.missions)
        for m in self.missions:
            if m.number in done - self._missions_done:
                model._emit(self.state, events, "mission", m.label, now)
        self._missions_done = done
        return events

    def tick(self, now: float, music_playing: bool, new_programs: int = 0) -> List:
        """Time passes. If the pet faints, hide a rescue puzzle for her to solve
        (again, if its folder was deleted: a pet must always be rescuable)."""
        events = model.tick(self.state, self.rules, now, music_playing, new_programs)
        if self.state.fainted and not rescue.is_in_place(self.state.rescue):
            try:
                self.state.rescue = rescue.create(self.level, self.rescue_dir, self.owner, self.rng)
            except OSError as e:          # her home is full or read-only: try again next minute
                print(f"Couldn't hide the rescue puzzle: {e}", flush=True)
        return events

    def activity(self, now: float) -> None:
        """A button was pressed: that wakes the pet up too."""
        self.state.last_activity_at = now

    def request(self, text: str, now: float) -> str:
        """Requests from the `pet` command: 'name Mochi', 'revive kiwi-42'.

        The answer goes on screen as a reaction, and into state.json, where the
        `pet` command reads it back. (A rescue shows the "revived" face instead.)
        """
        verb, _, arg = text.strip().partition(" ")
        handler = self._requests().get(verb)
        reply = handler(arg.strip(), now) if handler else f"Unknown request: {verb}"
        if not self._just_revived(now):
            self.state.last_event = {"kind": "said", "detail": reply, "at": now}
        self.state.last_activity_at = now
        return reply

    def _requests(self) -> Dict[str, Callable[[str, float], str]]:
        return {"name": self._rename, "revive": self._revive}

    def _just_revived(self, now: float) -> bool:
        ev = self.state.last_event
        return bool(ev) and ev.get("kind") == "revived" and ev.get("at") == now

    def _rename(self, name: str, now: float) -> str:
        if not name:
            return "Give it a name: pet name Mochi"
        if len(name) > MAX_NAME_LENGTH:
            return f"That's long! {MAX_NAME_LENGTH} letters at most."
        if not name.isprintable():
            return "Just letters, numbers and symbols please."
        self.state.name = name
        return f"Hello, {name}! Your missions: pet mission"

    def _revive(self, code: str, now: float) -> str:
        if not self.state.fainted:
            return "It's not fainted. It's fine!"
        if not rescue.check(self.state.rescue, code):
            return "That's not the code. Keep looking!"
        folder = Path(self.state.rescue.get("folder", self.rescue_dir))
        model.revive(self.state, self.rules, now)
        rescue.clear(folder)
        return "You saved me! Thank you!!"

    # --- for the screen ---------------------------------------------------------------
    @property
    def level(self) -> int:
        return model.level(self.state, self.rules)

    def mood(self, now: float, vitals=None, music_playing: bool = False, addresses=()) -> mood.Mood:
        return mood.current(self.state, self.rules, self.curriculum, now, vitals, music_playing, addresses)

    def cravings(self, limit: int = 3) -> list:
        return model.cravings(self.state, self.rules, self.curriculum, limit)

    def stat_bars(self) -> List[Tuple[str, float]]:
        """(label, percent) for each stat, in rules.toml order: what the screen draws."""
        bars = []
        for name, stat in self.rules["stats"].items():
            percent = 100 * self.state.stats.get(name, 0) / stat["max"] if stat["max"] else 0
            bars.append((stat.get("label", name.upper()), percent))
        return bars
