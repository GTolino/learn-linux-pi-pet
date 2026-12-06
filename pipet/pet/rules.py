"""Reading the game's settings: rules.toml (the numbers) and curriculum.toml (the cravings).

Both are checked when they're read, so a typo stops the screen straight away
with a message saying which line is wrong (`journalctl -u pet-screen -n 20`),
instead of crashing an hour later somewhere confusing.
"""
import tomllib
from numbers import Real
from pathlib import Path
from typing import Dict, List

HERE = Path(__file__).parent
FOOD = "food"          # the stat that makes the pet hungry, and faint when it's empty


class RulesError(ValueError):
    """Something in rules.toml or curriculum.toml doesn't make sense."""


def load_rules(path: Path = HERE / "rules.toml") -> dict:
    """Read and check rules.toml."""
    rules = tomllib.loads(Path(path).read_text())
    check_rules(rules)
    return rules


def load_curriculum(path: Path = HERE / "curriculum.toml") -> List[dict]:
    """Read and check curriculum.toml: a list of tiers, each with its commands."""
    tiers = tomllib.loads(Path(path).read_text()).get("tier", [])
    if not tiers:
        raise RulesError("curriculum.toml: needs at least one [[tier]]")
    for n, tier in enumerate(tiers, 1):
        for cmd in tier.get("commands", []):
            missing = {"name", "hint", "try"} - set(cmd)
            if missing:
                raise RulesError(f"curriculum.toml: tier {n}, {cmd}: needs {', '.join(sorted(missing))}")
    return tiers


def gains(rules: dict, happening: str) -> Dict[str, float]:
    """What one thing that happens gives the pet: {"food": 10, "xp": 10}. Missing = nothing."""
    return rules.get("gains", {}).get(happening, {})


def stat_names(rules: dict) -> List[str]:
    """The pet's stats, in the order they're written in rules.toml."""
    return list(rules["stats"])


# --- checking -----------------------------------------------------------------------

REQUIRED_NUMBERS = {
    "anti_spam": ["repeat_window_minutes"],
    "music": ["up_to", "bored_after_minutes"],
    "xp": ["levels_per_tier"],
    "sleep": ["idle_minutes", "night_start", "night_end"],
    "health": ["hot_celsius", "disk_full_percent", "memory_low_percent",
               "battery_low_percent", "busy_load"],
    "faint": ["starving_hours"],
    "moods": ["reaction_seconds", "hungry_below", "speech_change_minutes"],
}


def check_rules(rules: dict) -> None:
    """Raise RulesError, saying exactly what's wrong, if rules.toml can't work."""
    _check_stats(rules.get("stats"))
    names = set(rules["stats"])
    for section, keys in REQUIRED_NUMBERS.items():
        for key in keys:
            _need_number(rules.get(section, {}), key, f"[{section}]")
    for happening, table in rules.get("gains", {}).items():
        _check_amounts(table, names | {"xp"}, f"[gains.{happening}]")
    _check_amounts(rules["faint"].get("revive_to", {}), names, "[faint.revive_to]")
    _check_amounts(rules["moods"].get("happy_above", {}), names, "[moods.happy_above]")
    _check_levels(rules["xp"].get("levels"))
    if FOOD not in names:
        raise RulesError(f"rules.toml: [stats.{FOOD}] is needed: it's what makes the pet hungry")


def _check_stats(stats) -> None:
    if not isinstance(stats, dict) or not stats:
        raise RulesError("rules.toml: needs at least one [stats.NAME] section")
    for name, table in stats.items():
        where = f"[stats.{name}]"
        for key in ("max", "start", "decay_per_hour"):
            _need_number(table, key, where)
        for key in ("night_decay_per_hour", "max_gain_per_hour"):
            if key in table:
                _need_number(table, key, where)


def _check_amounts(table: dict, allowed: set, where: str) -> None:
    for key in table:
        if key not in allowed:
            raise RulesError(f"rules.toml: {where} {key}: no stat called {key!r} "
                             f"(stats: {', '.join(sorted(allowed))})")
        _need_number(table, key, where)


def _check_levels(levels) -> None:
    if not isinstance(levels, list) or not levels or levels[0] != 0 or levels != sorted(levels):
        raise RulesError("rules.toml: [xp] levels must start at 0 and go up, like [0, 40, 100]")


def _need_number(table: dict, key: str, where: str) -> None:
    value = table.get(key)
    if isinstance(value, bool) or not isinstance(value, Real):
        raise RulesError(f"rules.toml: {where} {key} must be a number, not {value!r}")
