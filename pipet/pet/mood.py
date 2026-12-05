"""How the pet feels right now: which face, and what it says.

The most important feeling wins, in this order:

    fainted > reaction (just learned something!) > sick (the Pi isn't well)
    > sleeping > hungry > bored > busy > happy > neutral
"""
from dataclasses import dataclass
from typing import List

from pipet.pet import model
from pipet.pet.faces import FACES


@dataclass
class Mood:
    key: str
    face: str
    speech: str


def _mood(key: str, speech: str) -> Mood:
    return Mood(key, FACES[key], speech)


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


REACTIONS = {
    "new_command": ("excited", "Yum! `{d}` is new! I love it"),
    "level_up":    ("proud",   "LEVEL {d}! New commands to taste!"),
    "achievement": ("proud",   "Achievement: {d}!"),
    "confused":    ("confused", "`{d}`? Never heard of it. Typo? (exit code 127 = not found)"),
    "revived":     ("love",    "You saved me! Thank you!!"),
    "said":        ("happy",   "{d}"),
}


def current(state: model.PetState, rules: dict, curriculum: list, now: float,
            vitals=None, music_playing: bool = False) -> Mood:
    m = rules["moods"]
    if state.fainted:
        hint = state.rescue["hint"] if state.rescue else "Help! Open a terminal..."
        return _mood("fainted", f"I fainted! {hint} Then: pet revive CODE")

    ev = state.last_event
    if ev and ev["kind"] in REACTIONS and now - ev["at"] < m["reaction_seconds"]:
        face, text = REACTIONS[ev["kind"]]
        return _mood(face, text.format(d=ev["detail"]))

    problems = pi_problems(vitals, rules)
    if problems:
        return _mood(*problems[0])

    if model.is_sleeping(state, rules, now, music_playing):
        return _mood("sleeping", "Zzz... (run a command to wake me)")

    crave = model.cravings(state, rules, curriculum, limit=3)
    if state.food < m["hungry_below"]:
        tip = f" Maybe `{crave[0]['name']}`?" if crave else ""
        return _mood("hungry", "I'm hungry... feed me a command!" + tip)

    if model.is_bored(state, rules, now, music_playing):
        return _mood("bored", "Just music again? Teach me something!")

    if vitals is not None and vitals.load1 is not None and vitals.load1 >= rules["health"]["busy_load"]:
        return _mood("busy", f"Working hard! Load {vitals.load1:.1f}")

    # Calm moments: rotate through cravings and tips, changing every few minutes.
    lines = []
    for c in crave:
        lines.append(f"Never tasted `{c['name']}`: {c['hint']}. Try: {c['try']}")
    lines.append(f"I know {len(state.known)} commands. LV {model.level(state, rules)}")
    if not crave:
        lines.append("I've tasted everything at this level! Level up for more")
    pick = lines[int(now // (m["speech_change_minutes"] * 60)) % len(lines)]
    happy = state.food > m["happy_food_above"] and state.fun > m["happy_fun_above"]
    return _mood("happy" if happy else "neutral", pick)
