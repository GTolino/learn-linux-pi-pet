"""The pet's brain: its stats, and the rules that change them.

Nothing here touches files, the screen or the clock. Every function is told the
time (`now`, seconds since 1970), so the tests can fast-forward days in a blink.

Two things change the pet:
  apply_command()  you ran a command in the terminal  -> food, fun, XP
  tick()           a minute passed                      -> hunger, boredom, fainting
Both return a list of Events ("new_command", "level_up", ...) the screen reacts to.
"""
import time
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

HERE = Path(__file__).parent


def load_rules(path: Path = HERE / "rules.toml") -> dict:
    return tomllib.loads(path.read_text())


def load_curriculum(path: Path = HERE / "curriculum.toml") -> List[dict]:
    return tomllib.loads(path.read_text())["tier"]


@dataclass
class CommandEvent:
    """One line from commands.log: what the shell hook saw."""
    ts: float
    exit_code: int
    names: List[str]               # command names only, e.g. ["ls", "grep"] for `ls | grep x`
    pipe: bool = False
    redirect: bool = False
    sudo: bool = False


@dataclass
class Event:
    kind: str                      # new_command, level_up, achievement, confused, fainted, revived
    detail: str = ""
    at: float = 0.0


@dataclass
class PetState:
    name: str = "Pet"
    born: float = 0.0
    food: float = 70.0
    fun: float = 60.0
    xp: int = 0
    known: Dict[str, dict] = field(default_factory=dict)        # command -> {"first": ts, "count": n}
    achievements: Dict[str, float] = field(default_factory=dict)  # id -> when earned
    recent: Dict[str, float] = field(default_factory=dict)       # command -> last time used
    active_days: List[str] = field(default_factory=list)          # "2026-12-24", days you used it
    last_command_at: float = 0.0
    last_activity_at: float = 0.0      # commands or button presses
    last_tick: float = 0.0
    gain_hour: int = 0                 # anti-spam: which hour we're counting food in
    gained_this_hour: float = 0.0
    music_since: Optional[float] = None   # music playing non-stop (with no commands) since
    starving_since: Optional[float] = None
    fainted: bool = False
    rescue: Optional[dict] = None      # the puzzle to solve when fainted
    last_event: Optional[dict] = None  # the latest reaction, for the screen
    rewarded_programs: List[str] = field(default_factory=list)
    log_offset: int = 0                # how far into commands.log we've read
    log_inode: int = 0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "PetState":
        known = {f for f in cls.__dataclass_fields__}
        return cls(**{k: v for k, v in data.items() if k in known})   # ignores old/unknown keys


ACHIEVEMENTS = {
    "first_command": "First command!",
    "first_pipe": "First pipe |",
    "first_redirect": "First redirect >",
    "first_sudo": "Used sudo",
    "read_the_manual": "Read the manual",
    "editor": "Edited a file with nano",
    "scripter": "Ran your own script",
    "learned_10": "10 commands learned",
    "learned_25": "25 commands learned",
    "learned_50": "50 commands learned",
    "streak_7": "7 days in a row",
    "rescuer": "Rescued your pet",
}


def level(state: PetState, rules: dict) -> int:
    return sum(1 for need in rules["xp"]["levels"] if state.xp >= need) or 1


def xp_to_next(state: PetState, rules: dict) -> Optional[int]:
    for need in rules["xp"]["levels"]:
        if state.xp < need:
            return need - state.xp
    return None


def is_night(now: float, rules: dict) -> bool:
    hour = time.localtime(now).tm_hour
    start, end = rules["sleep"]["night_start"], rules["sleep"]["night_end"]
    return hour >= start or hour < end if start > end else start <= hour < end


def night_share(start: float, end: float, rules: dict, step: float = 600) -> float:
    """How much of the time from start to end was night, from 0 to 1.

    The Pi may have been switched off all night: that time still counts as night.
    """
    n = max(1, round((end - start) / step))
    return sum(is_night(end - (i + 0.5) * (end - start) / n, rules) for i in range(n)) / n


def _clamp(v: float, hi: float) -> float:
    return max(0.0, min(hi, v))


def _event(state: PetState, events: List[Event], kind: str, detail: str, now: float) -> None:
    e = Event(kind, detail, now)
    events.append(e)
    state.last_event = asdict(e)


def award(state: PetState, rules: dict, key: str, now: float, events: List[Event]) -> None:
    if key in state.achievements:
        return
    state.achievements[key] = now
    state.xp += rules["xp"]["achievement"]
    _event(state, events, "achievement", ACHIEVEMENTS.get(key, key), now)


def _check_level(state, rules, before: int, now, events) -> None:
    after = level(state, rules)
    if after > before:
        _event(state, events, "level_up", str(after), now)


def apply_command(state: PetState, ev: CommandEvent, rules: dict) -> List[Event]:
    events: List[Event] = []
    now = ev.ts
    lvl_before = level(state, rules)
    food_rules, fun_rules, xp_rules = rules["food"], rules["fun"], rules["xp"]

    state.last_command_at = state.last_activity_at = now
    state.music_since = None                     # you did something: not "just music" anymore

    day = time.strftime("%Y-%m-%d", time.localtime(now))
    if day not in state.active_days:
        state.active_days = (state.active_days + [day])[-30:]
        state.xp += xp_rules["active_day"]
        if _streak(state.active_days) >= 7:
            award(state, rules, "streak_7", now, events)

    if ev.exit_code == 127:                      # "command not found"
        _event(state, events, "confused", ev.names[0] if ev.names else "?", now)
        return events
    if not ev.names:
        return events

    gain = 0.0
    for name in dict.fromkeys(ev.names):         # each command once per line
        if name not in state.known:
            state.known[name] = {"first": now, "count": 1}
            gain += food_rules["new_command"]
            state.fun = _clamp(state.fun + fun_rules["new_command"], fun_rules["max"])
            state.xp += xp_rules["new_command"]
            _event(state, events, "new_command", name, now)
        else:
            state.known[name]["count"] += 1
            if now - state.recent.get(name, 0) > food_rules["repeat_window_minutes"] * 60:
                gain += food_rules["known_command"]
        state.recent[name] = now
    if len(state.recent) > 100:                  # keep the brain small
        state.recent = dict(sorted(state.recent.items(), key=lambda kv: kv[1])[-60:])
    if ev.pipe or ev.redirect:
        gain += food_rules["pipe_or_redirect"]

    # anti-spam: only so much food per hour
    hour = int(now // 3600)
    if hour != state.gain_hour:
        state.gain_hour, state.gained_this_hour = hour, 0.0
    gain = min(gain, max(0.0, food_rules["max_gain_per_hour"] - state.gained_this_hour))
    state.gained_this_hour += gain
    if not state.fainted:                        # a fainted pet can't eat: rescue it first!
        state.food = _clamp(state.food + gain, food_rules["max"])
        if state.food > 0:
            state.starving_since = None

    # achievements
    names = set(ev.names)
    award(state, rules, "first_command", now, events)
    if ev.pipe:
        award(state, rules, "first_pipe", now, events)
    if ev.redirect:
        award(state, rules, "first_redirect", now, events)
    if ev.sudo:
        award(state, rules, "first_sudo", now, events)
    if "man" in names:
        award(state, rules, "read_the_manual", now, events)
    if "nano" in names:
        award(state, rules, "editor", now, events)
    if "./script" in names:
        award(state, rules, "scripter", now, events)
    for n in (10, 25, 50):
        if len(state.known) >= n:
            award(state, rules, f"learned_{n}", now, events)
    _check_level(state, rules, lvl_before, now, events)
    return events


def _streak(days: List[str]) -> int:
    """How many days in a row, ending with the most recent active day."""
    import datetime as dt
    dates = sorted({dt.date.fromisoformat(d) for d in days})
    run = 1
    for a, b in zip(reversed(dates[:-1]), reversed(dates)):
        if (b - a).days != 1:
            break
        run += 1
    return run if dates else 0


def tick(state: PetState, rules: dict, now: float, music_playing: bool,
         new_programs: int = 0) -> List[Event]:
    """Time passes. Call about once a minute."""
    events: List[Event] = []
    if not state.last_tick:
        state.last_tick = now
        return events
    # Usually a minute, but after the Pi was off it's the whole time it was off
    # (the clock knows), up to 3 days.
    seconds = max(0.0, min(now - state.last_tick, 3 * 24 * 3600))
    hours = seconds / 3600
    state.last_tick = now
    food_rules, fun_rules = rules["food"], rules["fun"]

    night = night_share(now - seconds, now, rules)
    state.food = _clamp(state.food - hours * (night * food_rules["night_decay_per_hour"]
                                             + (1 - night) * food_rules["decay_per_hour"]),
                        food_rules["max"])
    if music_playing:
        if state.music_since is None:
            state.music_since = now
        if is_bored(state, rules, now, music_playing):
            state.fun -= hours * fun_rules["bored_decay_per_hour"]
        elif state.fun < fun_rules["music_max"]:     # music helps, up to a point
            state.fun = min(fun_rules["music_max"], state.fun + hours * fun_rules["music_per_hour"])
        else:
            state.fun -= hours * fun_rules["decay_per_hour"]
    else:
        state.music_since = None
        state.fun -= hours * fun_rules["decay_per_hour"]
    if new_programs:
        state.fun += min(5, new_programs) * fun_rules["long_running_program"]
    state.fun = _clamp(state.fun, fun_rules["max"])

    if state.food <= 0:
        state.starving_since = state.starving_since or now
        if not state.fainted and now - state.starving_since >= rules["faint"]["starving_hours"] * 3600:
            state.fainted = True
            _event(state, events, "fainted", "", now)
    else:
        state.starving_since = None
    return events


def is_bored(state: PetState, rules: dict, now: float, music_playing: bool) -> bool:
    if not music_playing or state.music_since is None:
        return False
    since = max(state.music_since, state.last_command_at)
    return now - since >= rules["fun"]["bored_after_music_minutes"] * 60


def is_sleeping(state: PetState, rules: dict, now: float, music_playing: bool) -> bool:
    if music_playing:
        return False
    idle = now - max(state.last_activity_at, state.last_command_at)
    return is_night(now, rules) and idle > 600 or idle > rules["sleep"]["idle_minutes"] * 60


def revive(state: PetState, rules: dict, now: float) -> List[Event]:
    events: List[Event] = []
    state.fainted = False
    state.rescue = None
    state.starving_since = None
    state.food = max(state.food, rules["faint"]["revive_food"])
    state.fun = max(state.fun, rules["faint"]["revive_fun"])
    state.last_activity_at = now
    award(state, rules, "rescuer", now, events)
    _event(state, events, "revived", "", now)    # last, so the screen shows the happy face
    return events


def cravings(state: PetState, rules: dict, curriculum: List[dict], limit: int = 3) -> List[dict]:
    """Commands it hasn't tasted yet, from the tiers unlocked at its level."""
    tiers = min(len(curriculum), 1 + (level(state, rules) - 1) // 2)
    out = []
    for tier in curriculum[:tiers]:
        for cmd in tier["commands"]:
            if cmd["name"] not in state.known:
                out.append(cmd)
                if len(out) >= limit:
                    return out
    return out
