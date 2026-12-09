"""What the pet remembers (its "brain", saved as state.json), and the events it reacts to.

Plain data, no rules: the rules that change it are in model.py.
Look at a real one:  cat ~/.local/state/pet/state.json
"""
from datetime import date
from dataclasses import asdict, dataclass, field, fields
from numbers import Real
from typing import Dict, List, Optional

from pipet.pet.rules import stat_names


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
    """Something the screen reacts to: new_command, level_up, achievement, confused,
    fainted, revived, said."""
    kind: str
    detail: str = ""
    at: float = 0.0


@dataclass
class PetState:
    name: str = "Pet"
    born: float = 0.0
    stats: Dict[str, float] = field(default_factory=dict)          # "food" -> 70.0, one per [stats.X]
    xp: int = 0
    known: Dict[str, dict] = field(default_factory=dict)          # command -> {"first": ts, "count": n}
    achievements: Dict[str, float] = field(default_factory=dict)  # id -> when earned
    recent: Dict[str, float] = field(default_factory=dict)        # command -> last time used
    active_days: List[str] = field(default_factory=list)          # "2026-12-24", days you used it
    last_command_at: float = 0.0
    last_activity_at: float = 0.0      # commands or button presses
    last_tick: float = 0.0
    gain_hour: int = 0                 # anti-spam: which hour we're counting gains in...
    gained_this_hour: Dict[str, float] = field(default_factory=dict)   # ...and how much per stat
    music_since: Optional[float] = None   # music playing non-stop (with no commands) since
    starving_since: Optional[float] = None
    fainted: bool = False
    hatched: bool = True               # a new pet is an egg until its first command
    rescue: Optional[dict] = None      # the puzzle to solve when fainted
    last_event: Optional[dict] = None  # the latest reaction, for the screen
    log_offset: int = 0                # how far into commands.log we've read
    log_inode: int = 0

    @classmethod
    def newborn(cls, rules: dict, now: float) -> "PetState":
        """A brand-new pet: an egg, with every stat at its starting value."""
        return cls(born=now, stats=starting_stats(rules), hatched=False,
                   last_activity_at=now, last_tick=now)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict, rules: dict) -> "PetState":
        """Rebuild the pet from state.json. Raises ValueError if it's not a pet."""
        if not isinstance(data, dict):
            raise ValueError("state.json should be a { ... } of settings")
        data = _upgrade(dict(data))
        known_fields = {f.name for f in fields(cls)}
        state = cls(**{k: v for k, v in data.items() if k in known_fields})   # ignores unknown keys
        _check_types(state)
        state.add_missing_stats(rules)
        return state

    def add_missing_stats(self, rules: dict) -> None:
        """A stat added to rules.toml after the pet was born starts at its start value."""
        for name, start in starting_stats(rules).items():
            self.stats.setdefault(name, start)


def starting_stats(rules: dict) -> Dict[str, float]:
    """Every stat at its start value from rules.toml: {"food": 70.0, "fun": 60.0}."""
    return {name: float(rules["stats"][name]["start"]) for name in stat_names(rules)}


def _upgrade(data: dict) -> dict:
    """Brains saved by older versions: food and fun used to be on their own."""
    stats = data.setdefault("stats", {})
    for old in ("food", "fun"):
        if old in data and isinstance(stats, dict):
            stats.setdefault(old, data.pop(old))
    if isinstance(data.get("gained_this_hour"), Real):
        data["gained_this_hour"] = {"food": data["gained_this_hour"]}
    return data


# What each field must hold. A hand-edited state.json with "food": "lots" would
# otherwise crash the screen a minute later, again and again.
_NUMBER, _TEXT, _FLAG, _MAYBE_NUMBER, _MAYBE_DICT = "number", "text", "flag", "number or null", "{...} or null"
_TYPES = {
    "name": _TEXT, "born": _NUMBER, "xp": _NUMBER, "last_command_at": _NUMBER,
    "last_activity_at": _NUMBER, "last_tick": _NUMBER, "gain_hour": _NUMBER,
    "music_since": _MAYBE_NUMBER, "starving_since": _MAYBE_NUMBER, "fainted": _FLAG, "hatched": _FLAG,
    "rescue": _MAYBE_DICT, "last_event": _MAYBE_DICT, "log_offset": _NUMBER, "log_inode": _NUMBER,
}


def _is(value, kind: str) -> bool:
    number = isinstance(value, Real) and not isinstance(value, bool)
    return {_NUMBER: number, _TEXT: isinstance(value, str), _FLAG: isinstance(value, bool),
            _MAYBE_NUMBER: value is None or number,
            _MAYBE_DICT: value is None or isinstance(value, dict)}[kind]


def _check_types(state: PetState) -> None:
    for name, kind in _TYPES.items():
        if not _is(getattr(state, name), kind):
            raise ValueError(f"state.json: {name} should be a {kind}, not {getattr(state, name)!r}")
    for name in ("stats", "gained_this_hour", "achievements", "recent"):
        table = getattr(state, name)
        if not isinstance(table, dict) or not all(_is(v, _NUMBER) for v in table.values()):
            raise ValueError(f"state.json: {name} should be {{name: number, ...}}")
    if not isinstance(state.known, dict) or not all(
            isinstance(v, dict) and _is(v.get("count"), _NUMBER) and _is(v.get("first"), _NUMBER)
            for v in state.known.values()):
        raise ValueError('state.json: known should be {command: {"first": time, "count": number}}')
    if not isinstance(state.active_days, list) or not all(_is_date(d) for d in state.active_days):
        raise ValueError('state.json: active_days should be a list of dates like "2026-12-24"')


def _is_date(text) -> bool:
    try:
        date.fromisoformat(text)
        return True
    except (TypeError, ValueError):
        return False
