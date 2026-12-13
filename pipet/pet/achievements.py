"""Badges the pet earns. Each one is a line in ACHIEVEMENTS: an id, a title, and
how it's earned (a function that looks at the pet and the command it just saw).

Add your own, for example a badge for playing with the music:

    Achievement("dj", "Played with mpc", uses("mpc")),

Then restart the screen. `pet badges` lists them all.
"""
from dataclasses import dataclass
from datetime import date
from typing import Callable, List, Optional

from pipet.pet.state import CommandEvent, PetState

Check = Callable[[PetState, CommandEvent], bool]


@dataclass(frozen=True)
class Achievement:
    key: str                         # saved in state.json: never change it once it's earned
    title: str                       # what the screen shows
    earned_by: Optional[Check] = None   # None: the game gives it somewhere else (rescuer)


def uses(command: str) -> Check:
    """Earned by running this command."""
    return lambda state, ev: command in ev.names


def knows_at_least(count: int) -> Check:
    """Earned by knowing this many different commands."""
    return lambda state, ev: len(state.known) >= count


def days_in_a_row(days: int) -> Check:
    """Earned by using the terminal this many days in a row."""
    return lambda state, ev: day_streak(state.active_days) >= days


ACHIEVEMENTS: List[Achievement] = [
    Achievement("first_command", "First command!", lambda state, ev: True),
    Achievement("first_pipe", "First pipe |", lambda state, ev: ev.pipe),
    Achievement("first_redirect", "First redirect >", lambda state, ev: ev.redirect),
    Achievement("first_sudo", "Used sudo", lambda state, ev: ev.sudo),
    Achievement("read_the_manual", "Read the manual", uses("man")),
    Achievement("editor", "Edited a file with nano", uses("nano")),
    Achievement("scripter", "Ran your own script",            # it has to actually run
                lambda state, ev: "./script" in ev.names and ev.exit_code == 0),
    Achievement("learned_10", "10 commands learned", knows_at_least(10)),
    Achievement("learned_25", "25 commands learned", knows_at_least(25)),
    Achievement("learned_50", "50 commands learned", knows_at_least(50)),
    Achievement("streak_7", "7 days in a row", days_in_a_row(7)),
    Achievement("rescuer", "Rescued your pet"),
]

TITLES = {a.key: a.title for a in ACHIEVEMENTS}


def newly_earned(state: PetState, ev: CommandEvent) -> List[str]:
    """The ids of badges this command earns that the pet doesn't have yet."""
    return [a.key for a in ACHIEVEMENTS
            if a.earned_by and a.key not in state.achievements and a.earned_by(state, ev)]


def day_streak(days: List[str]) -> int:
    """How many days in a row, ending with the most recent active day."""
    dates = sorted({date.fromisoformat(d) for d in days}, reverse=True)
    streak = 1 if dates else 0
    for later, earlier in zip(dates, dates[1:]):
        if (later - earlier).days != 1:
            break
        streak += 1
    return streak
