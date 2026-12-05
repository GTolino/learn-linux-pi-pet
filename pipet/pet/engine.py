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
from typing import List, Optional, Tuple

from pipet import config
from pipet.pet import model, mood, rescue
from pipet.pet.sources import CommandLog


class PetEngine:
    def __init__(self, state_file: Path = None, log_file: Path = None, rescue_dir: Path = None,
                 rules: dict = None, curriculum: list = None,
                 owner: Optional[Tuple[int, int]] = None, rng: random.Random = None,
                 now: float = None):
        self.state_file = Path(state_file or config.STATE_FILE)
        self.rescue_dir = Path(rescue_dir or config.RESCUE_DIR)
        self.rules = rules or model.load_rules()
        self.curriculum = curriculum or model.load_curriculum()
        self.owner = owner
        self.rng = rng or random.Random()
        self.state = self.load(now if now is not None else time.time())
        self.log = CommandLog(log_file or config.COMMAND_LOG, self.state.log_offset, self.state.log_inode)

    # --- the brain file -------------------------------------------------------------
    def load(self, now: float) -> model.PetState:
        try:
            return model.PetState.from_dict(json.loads(self.state_file.read_text()))
        except FileNotFoundError:
            pass                                  # no brain yet: a brand-new pet
        except (OSError, ValueError, TypeError, AttributeError) as e:
            # A broken brain (a typo after editing it by hand?). Never overwrite it:
            # keep it next to the new one, so it can be fixed and put back.
            backup = self.state_file.with_name(f"state.broken-{int(now)}.json")
            try:
                os.replace(self.state_file, backup)
                print(f"Couldn't read {self.state_file} ({e}). Kept it as {backup}; "
                      f"starting a new pet.", flush=True)
            except OSError:
                pass
        return model.PetState(born=now, food=self.rules["food"]["start"],
                              fun=self.rules["fun"]["start"], last_activity_at=now,
                              last_tick=now)

    def save(self) -> None:
        self.state.log_offset, self.state.log_inode = self.log.offset, self.log.inode
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.state_file.with_suffix(".tmp")
        with open(tmp, "w") as f:
            f.write(json.dumps(self.state.to_dict(), indent=2, sort_keys=True))
            f.flush()
            os.fsync(f.fileno())                  # really on the SD card, even if the power goes
        if self.owner:
            for p in (tmp, self.state_file.parent):
                try:
                    os.chown(p, *self.owner)
                except OSError:
                    pass
        os.replace(tmp, self.state_file)       # all-or-nothing: never a half-written brain

    # --- things that happen ---------------------------------------------------------
    def poll(self) -> int:
        """Read new commands from the log and feed them to the pet. Returns how many."""
        commands = self.log.read_new()
        for ev in commands:
            model.apply_command(self.state, ev, self.rules)
        return len(commands)

    def tick(self, now: float, music_playing: bool, new_programs: int = 0) -> List[model.Event]:
        events = model.tick(self.state, self.rules, now, music_playing, new_programs)
        if self.state.fainted and not self.state.rescue:
            self.state.rescue = rescue.create(self.level, self.rescue_dir, self.owner, self.rng)
        return events

    def activity(self, now: float) -> None:
        """A button was pressed: that wakes the pet up too."""
        self.state.last_activity_at = now

    def request(self, text: str, now: float) -> str:
        """Requests from the `pet` command: 'name Mochi', 'revive kiwi-42'.

        The answer is also put on screen as a reaction, and in state.json, where
        the `pet` command reads it back.
        """
        reply = self._request(text, now)
        if not (self.state.last_event and self.state.last_event["kind"] in ("revived", "achievement")
                and self.state.last_event["at"] == now):
            self.state.last_event = {"kind": "said", "detail": reply, "at": now}
        self.state.last_activity_at = now
        return reply

    def _request(self, text: str, now: float) -> str:
        verb, _, arg = text.strip().partition(" ")
        if verb == "name":
            name = arg.strip()
            if not name:
                return "Give it a name: pet name Mochi"
            if len(name) > 12:
                return "That's long! 12 letters at most."
            if not name.isprintable():
                return "Just letters, numbers and symbols please."
            self.state.name = name
            return f"Hello, {name}!"
        if verb == "revive":
            if not self.state.fainted:
                return "It's not fainted. It's fine!"
            if rescue.check(self.state.rescue, arg):
                folder = Path(self.state.rescue.get("folder", self.rescue_dir))
                model.revive(self.state, self.rules, now)
                rescue.clear(folder)
                return "You saved me! Thank you!!"
            return "That's not the code. Keep looking!"
        return f"Unknown request: {verb}"

    # --- for the screen ---------------------------------------------------------------
    @property
    def level(self) -> int:
        return model.level(self.state, self.rules)

    def mood(self, now: float, vitals=None, music_playing: bool = False) -> mood.Mood:
        return mood.current(self.state, self.rules, self.curriculum, now, vitals, music_playing)

    def cravings(self, limit: int = 3) -> list:
        return model.cravings(self.state, self.rules, self.curriculum, limit)
