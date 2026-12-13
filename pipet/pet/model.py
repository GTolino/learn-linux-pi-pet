"""The pet's life: the rules that change its stats, XP and badges.

Nothing here touches files, the screen or the clock. Every function is told the
time (`now`, seconds since 1970), so the tests can fast-forward days in a blink.
All the numbers come from rules.toml.

Three things change the pet:
  apply_command()  you ran a command in the terminal  -> stats, XP, badges
  tick()           time passed (about a minute)        -> hunger, boredom, fainting
  revive()         you solved the rescue puzzle        -> back on its feet
Each returns a list of Events ("new_command", "level_up", ...) the screen reacts to.
"""
import time
from dataclasses import asdict
from itertools import islice
from typing import Dict, List, Optional

from pipet.pet import achievements, missions
from pipet.pet.rules import FOOD, gains, stat_names
from pipet.pet.state import CommandEvent, Event, PetState, starting_stats

COMMAND_NOT_FOUND = 127          # bash's exit code when there's no such command
MAX_CATCH_UP_HOURS = 72          # after the Pi was off longer than this, count only 3 days
MAX_PROGRAMS_PER_TICK = 5        # starting lots of programs at once only counts as 5


# --- levels ---------------------------------------------------------------------------

def level(state: PetState, rules: dict) -> int:
    """The level for the pet's XP: 1 at the start."""
    return max(1, sum(1 for need in rules["xp"]["levels"] if state.xp >= need))


def xp_to_next(state: PetState, rules: dict) -> Optional[int]:
    """XP still needed for the next level, or None at the top level."""
    return next((need - state.xp for need in rules["xp"]["levels"] if state.xp < need), None)


def cravings(state: PetState, rules: dict, curriculum: List[dict], limit: int = 3) -> List[dict]:
    """Commands it hasn't tasted yet, from the tiers of curriculum.toml unlocked at its level.
    Commands a later mission teaches wait for that mission (missions.saved_for_later)."""
    unlocked = 1 + (level(state, rules) - 1) // rules["xp"]["levels_per_tier"]
    later = missions.saved_for_later(state)
    untasted = (cmd for tier in curriculum[:unlocked] for cmd in tier["commands"]
                if cmd["name"] not in state.known and cmd["name"] not in later)
    return list(islice(untasted, limit))


# --- day and night --------------------------------------------------------------------

def is_night(now: float, rules: dict) -> bool:
    """Between night_start and night_end (which can go past midnight)."""
    hour = time.localtime(now).tm_hour
    start, end = rules["sleep"]["night_start"], rules["sleep"]["night_end"]
    return hour >= start or hour < end if start > end else start <= hour < end


def night_share(start: float, end: float, rules: dict, step: float = 600) -> float:
    """How much of the time from start to end was night, from 0 to 1.

    The Pi may have been switched off all night: that time still counts as night.
    """
    n = max(1, round((end - start) / step))
    return sum(is_night(end - (i + 0.5) * (end - start) / n, rules) for i in range(n)) / n


# --- changing the pet -----------------------------------------------------------------

def _emit(state: PetState, events: List[Event], kind: str, detail: str, now: float) -> None:
    """Record an event, and make it the reaction the screen shows."""
    event = Event(kind, detail, now)
    events.append(event)
    state.last_event = asdict(event)


def _clamp(value: float, highest: float) -> float:
    return max(0.0, min(highest, value))


def _allowed_this_hour(state: PetState, rules: dict, stat: str, amount: float, now: float) -> float:
    """Anti-spam: cut a gain down to what's left of the stat's max_gain_per_hour."""
    cap = rules["stats"][stat].get("max_gain_per_hour")
    if cap is None or amount <= 0:
        return amount
    hour = int(now // 3600)
    if hour != state.gain_hour:
        state.gain_hour, state.gained_this_hour = hour, {}
    allowed = min(amount, max(0.0, cap - state.gained_this_hour.get(stat, 0.0)))
    state.gained_this_hour[stat] = state.gained_this_hour.get(stat, 0.0) + allowed
    return allowed


def give(state: PetState, rules: dict, amounts: Dict[str, float], now: float) -> None:
    """Add amounts to the pet: "xp" to its XP, anything else to that stat.

    A fainted pet can't eat or play (rescue it first!), but still learns: XP counts.
    """
    for key, amount in amounts.items():
        if key == "xp":
            state.xp += int(amount)
        elif key in state.stats and not (state.fainted and amount > 0):
            amount = _allowed_this_hour(state, rules, key, amount, now)
            state.stats[key] = _clamp(state.stats[key] + amount, rules["stats"][key]["max"])


def _add(total: Dict[str, float], more: Dict[str, float]) -> None:
    for key, amount in more.items():
        total[key] = total.get(key, 0) + amount


def award(state: PetState, rules: dict, key: str, now: float, events: List[Event]) -> None:
    """Give a badge (once), with its XP."""
    if key in state.achievements:
        return
    state.achievements[key] = now
    give(state, rules, gains(rules, "achievement"), now)
    _emit(state, events, "achievement", achievements.TITLES.get(key, key), now)


# --- you ran a command ------------------------------------------------------------------

def apply_command(state: PetState, ev: CommandEvent, rules: dict,
                  can_hatch: bool = True) -> List[Event]:
    """You ran a command: the pet eats, learns, maybe earns a badge or a level.

    An egg hatches on its first command, but only when can_hatch (the Pi is on
    Wi-Fi). Until then commands don't count: hatching is the reward for setting
    up Wi-Fi, so she can't end up with a pet she can only reach by cable.
    """
    if not state.hatched:
        return _hatch(state, ev, rules) if can_hatch else []
    events: List[Event] = []
    now, level_before = ev.ts, level(state, rules)
    _note_command_time(state, now)
    _count_active_day(state, rules, now)
    if ev.exit_code == COMMAND_NOT_FOUND:
        _emit(state, events, "confused", ev.names[0] if ev.names else "?", now)
        return events
    if not ev.names:
        return events
    meal = _taste(state, rules, ev, events)
    if ev.pipe or ev.redirect:
        _add(meal, gains(rules, "pipe_or_redirect"))
    give(state, rules, meal, now)
    for key in achievements.newly_earned(state, ev):
        award(state, rules, key, now, events)
    _announce_level_up(state, rules, level_before, now, events)
    return events


def _hatch(state: PetState, ev: CommandEvent, rules: dict) -> List[Event]:
    """Out of the egg: born now, with fresh stats (however long it sat in its box).
    The command still counts, and "hatched" comes last, so it's what the screen shows."""
    state.hatched, state.born, state.last_tick = True, ev.ts, ev.ts
    state.stats = starting_stats(rules)
    events = apply_command(state, ev, rules)
    _emit(state, events, "hatched", "", ev.ts)
    return events


def _note_command_time(state: PetState, now: float) -> None:
    state.last_command_at = state.last_activity_at = now
    state.music_since = None                     # you did something: not "just music" anymore


def _count_active_day(state: PetState, rules: dict, now: float) -> None:
    """The first command of a day gives the active_day gains. Remembers 30 days."""
    day = time.strftime("%Y-%m-%d", time.localtime(now))
    if day not in state.active_days:
        state.active_days = (state.active_days + [day])[-30:]
        give(state, rules, gains(rules, "active_day"), now)


def _taste(state: PetState, rules: dict, ev: CommandEvent, events: List[Event]) -> Dict[str, float]:
    """Each command on the line, once: a new one is a feast, a known one a snack
    (unless it was had in the last few minutes). Returns what it all adds up to."""
    meal: Dict[str, float] = {}
    window = rules["anti_spam"]["repeat_window_minutes"] * 60
    for name in dict.fromkeys(ev.names):
        if name not in state.known:
            state.known[name] = {"first": ev.ts, "count": 1}
            _add(meal, gains(rules, "new_command"))
            _emit(state, events, "new_command", name, ev.ts)
        else:
            state.known[name]["count"] += 1
            if ev.ts - state.recent.get(name, 0) > window:
                _add(meal, gains(rules, "known_command"))
        state.recent[name] = ev.ts
    _forget_old_recent(state)
    return meal


def _forget_old_recent(state: PetState, keep: int = 60, limit: int = 100) -> None:
    """Keep the brain small: only the most recently used commands."""
    if len(state.recent) > limit:
        state.recent = dict(sorted(state.recent.items(), key=lambda kv: kv[1])[-keep:])


def _announce_level_up(state: PetState, rules: dict, before: int, now: float,
                       events: List[Event]) -> None:
    after = level(state, rules)
    if after > before:
        _emit(state, events, "level_up", str(after), now)


# --- time passes ----------------------------------------------------------------------

def tick(state: PetState, rules: dict, now: float, music_playing: bool,
         new_programs: int = 0) -> List[Event]:
    """Time passes: stats drift, music cheers it up (or bores it), it may faint.

    Call about once a minute. After the Pi was off, the gap is the whole time it
    was off (the clock knows), up to MAX_CATCH_UP_HOURS.
    """
    events: List[Event] = []
    if not state.last_tick or not state.hatched:   # an egg doesn't get hungry or bored
        state.last_tick = now
        return events
    hours = _hours_since_last_tick(state, now)
    night = night_share(now - hours * 3600, now, rules)
    _track_music(state, music_playing, now)
    bored = is_bored(state, rules, now, music_playing)
    for name in stat_names(rules):
        state.stats[name] = _drift(state.stats[name], name, rules, hours, night, music_playing, bored)
    if new_programs:
        program_fun = gains(rules, "long_running_program")
        give(state, rules, {k: v * min(MAX_PROGRAMS_PER_TICK, new_programs) for k, v in program_fun.items()}, now)
    _check_starving(state, rules, now, events)
    return events


def _hours_since_last_tick(state: PetState, now: float) -> float:
    """Hours since the last tick (0 if the clock went backwards), and remember now."""
    seconds = max(0.0, min(now - state.last_tick, MAX_CATCH_UP_HOURS * 3600))
    state.last_tick = now
    return seconds / 3600


def _track_music(state: PetState, music_playing: bool, now: float) -> None:
    if not music_playing:
        state.music_since = None
    elif state.music_since is None:
        state.music_since = now


def _drift(value: float, name: str, rules: dict, hours: float, night: float,
           music_playing: bool, bored: bool) -> float:
    """One stat after `hours`: music helps it (up to music.up_to) until the pet is
    bored of it; otherwise it decays, slower for the part that was night."""
    stat = rules["stats"][name]
    music_gain = gains(rules, "music_per_hour").get(name)
    bored_gain = gains(rules, "bored_per_hour").get(name)
    up_to = rules["music"]["up_to"]
    if music_playing and bored and bored_gain is not None:
        value += hours * bored_gain
    elif music_playing and not bored and music_gain and value < up_to:
        value = min(up_to, value + hours * music_gain)
    else:
        night_rate = stat.get("night_decay_per_hour", stat["decay_per_hour"])
        value -= hours * (night * night_rate + (1 - night) * stat["decay_per_hour"])
    return _clamp(value, stat["max"])


def _check_starving(state: PetState, rules: dict, now: float, events: List[Event]) -> None:
    """Food at 0 for starving_hours: it faints (and stays fainted until rescued)."""
    if state.stats[FOOD] > 0:
        state.starving_since = None
        return
    state.starving_since = state.starving_since or now
    if not state.fainted and now - state.starving_since >= rules["faint"]["starving_hours"] * 3600:
        state.fainted = True
        _emit(state, events, "fainted", "", now)


# --- how it is right now ------------------------------------------------------------

def is_bored(state: PetState, rules: dict, now: float, music_playing: bool) -> bool:
    """Music has been playing for a long time and you haven't typed anything."""
    if not music_playing or state.music_since is None:
        return False
    since = max(state.music_since, state.last_command_at)
    return now - since >= rules["music"]["bored_after_minutes"] * 60


def is_sleeping(state: PetState, rules: dict, now: float, music_playing: bool) -> bool:
    """Nothing happened for 10 minutes at night, or for idle_minutes in the day (0: it
    never naps in the day, so you see it hungry or happy instead), and no music."""
    if music_playing:
        return False
    idle = now - max(state.last_activity_at, state.last_command_at)
    nap = rules["sleep"]["idle_minutes"]
    return (is_night(now, rules) and idle > 600) or bool(nap and idle > nap * 60)


# --- rescue -----------------------------------------------------------------------

def revive(state: PetState, rules: dict, now: float) -> List[Event]:
    """You solved the rescue puzzle: it wakes up with at least [faint.revive_to]."""
    events: List[Event] = []
    state.fainted, state.rescue, state.starving_since = False, None, None
    for name, least in rules["faint"].get("revive_to", {}).items():
        state.stats[name] = max(state.stats[name], least)
    state.last_activity_at = now
    award(state, rules, "rescuer", now, events)
    _emit(state, events, "revived", "", now)    # last, so the screen shows the happy face
    return events
