"""Which mission are you on? Worked out from what the pet already knows.

missions.toml says, for each mission, what proves you did it: commands the pet
has tasted, badges, or giving it a name. Nothing is saved: the pet looks at its
own memory (state.json) each time, so missions can be done in any order.
"""
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import List, Optional, Set

from pipet.pet import achievements
from pipet.pet.rules import RulesError
from pipet.pet.state import PetState

HERE = Path(__file__).parent
REPO = HERE.parent.parent                 # ~/pi-pet: where the missions/ folder is
GITHUB = "https://github.com/GTolino/learn-linux-pi-pet/blob/main/"
DEFAULT_NAME = PetState.name              # a pet still called this hasn't been named
# How to earn a badge, in words. Badges not listed here show their title.
BADGE_HOW = {
    "first_pipe": "a pipe |",
    "first_redirect": "a redirect >",
    "first_sudo": "something with sudo",
    "scripter": "your own script (./...)",
    "editor": "editing a file with nano",
}


@dataclass(frozen=True)
class Mission:
    number: str
    title: str
    file: str
    proof: tuple

    @property
    def label(self) -> str:
        return f"{self.number} {self.title}"

    @property
    def optional(self) -> bool:
        return not self.proof

    @property
    def path(self) -> Path:
        return REPO / self.file

    @property
    def short_path(self) -> str:
        """~/pi-pet/missions/... : shorter to type."""
        try:
            return "~/" + str(self.path.relative_to(Path.home()))
        except ValueError:
            return str(self.path)


def load_missions(path: Path = HERE / "missions.toml") -> List[Mission]:
    """Read and check missions.toml."""
    found = tomllib.loads(Path(path).read_text()).get("mission", [])
    if not found:
        raise RulesError("missions.toml: needs at least one [[mission]]")
    out = []
    for m in found:
        missing = {"number", "title", "file", "proof"} - set(m)
        if missing:
            raise RulesError(f"missions.toml: {m.get('number', m)}: needs {', '.join(sorted(missing))}")
        for item in m["proof"]:
            if item.startswith("badge:") and item[6:] not in achievements.TITLES:
                raise RulesError(f"missions.toml: {m['number']}: no badge called {item[6:]!r}")
        out.append(Mission(str(m["number"]), m["title"], m["file"], tuple(m["proof"])))
    return out


@lru_cache(maxsize=1)
def _the_missions() -> tuple:
    return tuple(load_missions())


def saved_for_later(state: PetState, missions: Optional[List[Mission]] = None) -> Set[str]:
    """Commands that prove a mission AFTER the one you're on. The pet doesn't crave
    these yet, so a mission is never ticked off before you've read it."""
    missions = list(_the_missions()) if missions is None else missions
    now = current(state, missions)
    if now is None:
        return set()
    later = missions[missions.index(now) + 1:]
    return {item for m in later for item in m.proof
            if not item.startswith("badge:") and item != "named"}


def is_done(state: PetState, item: str) -> bool:
    """One proof item: a command, a badge, or `named`."""
    if item == "named":
        return state.name != DEFAULT_NAME
    if item.startswith("badge:"):
        return item[6:] in state.achievements
    return item in state.known


def missing(state: PetState, mission: Mission) -> List[str]:
    return [item for item in mission.proof if not is_done(state, item)]


def finished(state: PetState, missions: List[Mission]) -> Set[str]:
    """The numbers of the missions you've done (optional ones never count as done)."""
    return {m.number for m in missions if not m.optional and not missing(state, m)}


def current(state: PetState, missions: List[Mission]) -> Optional[Mission]:
    """The first mission not done yet, skipping optional ones. None: all done!"""
    done = finished(state, missions)
    return next((m for m in missions if not m.optional and m.number not in done), None)


def describe(item: str) -> str:
    """A proof item in words: 'grep', 'a pipe |', 'give me a name (pet name ...)'."""
    if item == "named":
        return "give me a name (pet name ...)"
    if item.startswith("badge:"):
        key = item[6:]
        return BADGE_HOW.get(key) or f'the badge "{achievements.TITLES.get(key, key)}"'
    return item


def goal(mission: Mission) -> str:
    """The mission's **Goal:** paragraph, as one line. "" if the file isn't there."""
    try:
        text = mission.path.read_text()
    except OSError:
        return ""
    lines = []
    for line in text.splitlines():
        if line.startswith("**Goal:**"):
            lines.append("Goal: " + line.removeprefix("**Goal:**").strip())
        elif lines and line.strip():
            lines.append(line.strip())
        elif lines:
            break
    return " ".join(lines)


def where(state: PetState, missions: List[Mission]) -> str:
    """One line for `pet` and `pet tips`."""
    m = current(state, missions)
    if m is None:
        extra = [x for x in missions if x.optional]
        return "All missions done!" + (f" Mission {extra[0].number} when you're ready." if extra else "")
    done = len(m.proof) - len(missing(state, m))
    return f"Mission {m.label}  ({done} of {len(m.proof)} done)"
