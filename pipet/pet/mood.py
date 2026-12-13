"""How the pet feels right now: which face, and what it says.

The first feeling in MOODS that applies wins, so the order is the priority:

    egg > fainted > reaction (just learned something!) > sick (the Pi isn't well)
    > sleeping > hungry > bored > busy > (otherwise) happy or neutral

Add a mood: write a function like the ones below that returns a Mood (or None
when it doesn't apply), put it in MOODS, and give it a face in faces.py.
"""
from dataclasses import dataclass
from typing import Callable, List, Optional, Sequence, Tuple

from pipet import config
from pipet.pet import model
from pipet.pet.faces import FACES
from pipet.pet.rules import FOOD
from pipet.pet.state import PetState


@dataclass
class Mood:
    key: str
    face: str
    speech: str
    banner: str = ""                 # a bold line in place of the stats (the egg's ssh line)


@dataclass
class Situation:
    """Everything a mood may look at."""
    state: PetState
    rules: dict
    curriculum: list
    now: float
    vitals: object = None            # sources.Vitals, or None if unknown
    music_playing: bool = False
    addresses: Sequence[Tuple[str, str]] = ()   # [("eth0", "192.168.1.42")]: only read for the egg


def _mood(key: str, speech: str, banner: str = "") -> Mood:
    return Mood(key, FACES[key], speech, banner)


REACTIONS = {
    "new_command": ("excited", "Yum! `{d}` is new! I love it"),
    "level_up":    ("proud",   "LEVEL {d}! What I want next: pet tips"),
    "achievement": ("proud",   "Achievement: {d}!"),
    "confused":    ("confused", "`{d}`? Never heard of it. Typo? (exit code 127 = not found)"),
    "revived":     ("love",    "You saved me! Thank you!!"),
    "hatched":     ("excited", "I hatched! Hi!! Give me a name, like: pet name Mochi"),
    "mission":     ("proud",   "Mission {d} done! What's next: pet mission"),
    "combo":       ("proud",   "{d}"),         # several at once, see merged()
    "said":        ("happy",   "{d}"),
}


def pi_problems(vitals, rules: dict) -> List[tuple]:
    """What's wrong with the Pi, worst first: (face, message)."""
    if vitals is None:
        return []
    h = rules["health"]
    out = []
    if vitals.undervoltage:
        out.append(("sick", "I feel weak... not enough power! Check the cable. `vcgencmd get_throttled`"))
    if vitals.temp_c is not None and vitals.temp_c >= h["hot_celsius"]:
        out.append(("hot", f"I'm hot! {vitals.temp_c:.0f}°C. Who's working so hard? Try `htop`"))
    if vitals.disk_used_pct is not None and vitals.disk_used_pct >= h["disk_full_percent"]:
        out.append(("sick", f"I'm stuffed! SD card {vitals.disk_used_pct:.0f}% full. Try `df -h`"))
    if vitals.mem_avail_pct is not None and vitals.mem_avail_pct < h["memory_low_percent"]:
        out.append(("sick", "Dizzy... memory is almost full. Try `free -h`"))
    if vitals.battery is not None and vitals.battery < h["battery_low_percent"] and not vitals.charging:
        out.append(("sleeping", f"Battery {vitals.battery}%... I need a charge!"))
    return out


# --- the moods, in order -------------------------------------------------------------

def wifi_address(addresses: Sequence[Tuple[str, str]]) -> Optional[str]:
    """The Pi's Wi-Fi address (wlan0...), or None if it isn't on Wi-Fi."""
    return next((ip for iface, ip in addresses if iface.startswith("wl")), None)


def egg(s: Situation) -> Optional[Mood]:
    """Not hatched yet: say how to get in, step by step. It hatches on the first
    command typed once the Pi is on Wi-Fi (model.apply_command)."""
    if s.state.hatched:
        return None
    if not s.addresses:
        return _mood("egg", "Almost hatching! Plug my cable into your router.", "No network yet")
    wifi = wifi_address(s.addresses)
    if wifi is None:
        return _mood("egg_hatching", "Connect from a laptop, then give me Wi-Fi: sudo raspi-config",
                     f"ssh {config.PET_USER}@{s.addresses[0][1]}")
    return _mood("egg_hatching", "Wi-Fi works! Now type anything to hatch me!",
                 f"ssh {config.PET_USER}@{wifi}")


def fainted(s: Situation) -> Optional[Mood]:
    if not s.state.fainted:
        return None
    hint = s.state.rescue["hint"] if s.state.rescue else "Help! Open a terminal..."
    return _mood("fainted", f"I fainted! {hint} Then: pet revive CODE")


def reacting(s: Situation) -> Optional[Mood]:
    """Something just happened (a new command, a level...): show it for a while."""
    ev = s.state.last_event
    if not ev or ev.get("kind") not in REACTIONS or s.now - ev.get("at", 0) >= s.rules["moods"]["reaction_seconds"]:
        return None
    face, text = REACTIONS[ev["kind"]]
    return _mood(face, text.format(d=ev.get("detail", "")))


def unwell(s: Situation) -> Optional[Mood]:
    problems = pi_problems(s.vitals, s.rules)
    return _mood(*problems[0]) if problems else None


def sleeping(s: Situation) -> Optional[Mood]:
    if model.is_sleeping(s.state, s.rules, s.now, s.music_playing):
        return _mood("sleeping", "Zzz... (run a command to wake me)")
    return None


def hungry(s: Situation) -> Optional[Mood]:
    if s.state.stats[FOOD] >= s.rules["moods"]["hungry_below"]:
        return None
    crave = model.cravings(s.state, s.rules, s.curriculum, limit=1)
    tip = f" Maybe `{crave[0]['name']}`?" if crave else ""
    return _mood("hungry", "I'm hungry... feed me a command!" + tip)


def bored(s: Situation) -> Optional[Mood]:
    if model.is_bored(s.state, s.rules, s.now, s.music_playing):
        return _mood("bored", "Just music again? Teach me something!")
    return None


def busy(s: Situation) -> Optional[Mood]:
    load = getattr(s.vitals, "load1", None)
    if load is not None and load >= s.rules["health"]["busy_load"]:
        return _mood("busy", f"Working hard! Load {load:.1f}")
    return None


def calm(s: Situation) -> Mood:
    """Nothing special: rotate through cravings and tips, changing every few minutes."""
    crave = model.cravings(s.state, s.rules, s.curriculum, limit=3)
    lines = [f"Never tasted `{c['name']}`: {_sentence(c['hint'])} Try: {c['try']}" for c in crave]
    lines.append(f"I know {len(s.state.known)} commands. LV {model.level(s.state, s.rules)}")
    if not crave:
        lines.append("I've tasted everything for now! Level up, or do your next mission")
    pick = lines[int(s.now // (s.rules["moods"]["speech_change_minutes"] * 60)) % len(lines)]
    return _mood("happy" if is_happy(s.state, s.rules) else "neutral", pick)


def _sentence(text: str) -> str:
    """'where am I?' stays as it is, 'copy a file' gets its full stop."""
    return text if text.endswith(("?", "!", ".")) else text + "."


# One command can do several things at once: be new, earn a badge, level up and
# finish a mission. The screen says them all in one bubble, most important first,
# instead of the last one hiding the others. The bubble holds about 4 short lines.
SHORT = {
    "mission":     "Mission {n} done!",
    "level_up":    "LEVEL {d}!",
    "achievement": "Badge: {d}!",
    "new_command": "Yum, `{d}`!",
}
MERGED_MAX_CHARS = 62


def merged(events) -> str:
    """One bubble for several things that happened together, or "" if there's
    only one kind of thing to say (or it just hatched: that speaks alone)."""
    if any(e.kind == "hatched" for e in events):
        return ""
    seen, parts = set(), []
    for kind in SHORT:                               # most important first
        for e in events:
            if e.kind == kind and kind not in seen:   # one of each kind is enough
                seen.add(kind)
                parts.append(SHORT[kind].format(d=e.detail, n=e.detail.split(" ")[0]))
    if len(parts) < 2:
        return ""
    text = parts[0]
    for part in parts[1:]:
        if len(text) + 1 + len(part) <= MERGED_MAX_CHARS:
            text += " " + part
    if "mission" in seen and len(text) + len(" Next: pet mission") <= MERGED_MAX_CHARS:
        text += " Next: pet mission"
    return text


def is_happy(state: PetState, rules: dict) -> bool:
    """Every stat in [moods.happy_above] is above its number."""
    return all(state.stats.get(name, 0) > least
               for name, least in rules["moods"].get("happy_above", {}).items())


MOODS: List[Callable[[Situation], Optional[Mood]]] = [
    egg, fainted, reacting, unwell, sleeping, hungry, bored, busy,
]


def current(state: PetState, rules: dict, curriculum: list, now: float,
            vitals=None, music_playing: bool = False, addresses=()) -> Mood:
    """The pet's mood right now: the first of MOODS that applies, or calm."""
    s = Situation(state, rules, curriculum, now, vitals, music_playing, addresses)
    for mood in MOODS:
        found = mood(s)
        if found:
            return found
    return calm(s)
