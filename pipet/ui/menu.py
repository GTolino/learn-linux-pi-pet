"""A menu you can drive with ONE button.

    single tap : move down (wraps around at the bottom)
    double tap : select
    long press : back (from the top level: close the menu)

A menu is a tree of Items. An Item either does something (action) or opens a
sub-menu (children). Labels and children can be functions, so they are worked
out fresh every time: "Shuffle: on" always shows the real current setting.
"""
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Union

# What an action asks the menu to do next:
STAY = "stay"     # keep the menu open where it is (e.g. after toggling shuffle)
BACK = "back"     # go up one level
CLOSE = "close"   # close the menu, show "now playing"
NONE = None       # the action already changed the screen itself (e.g. a message)

Label = Union[str, Callable[[], str]]


@dataclass
class Item:
    label: Label
    action: Optional[Callable[[], Optional[str]]] = None
    children: Optional[Callable[[], List["Item"]]] = None
    start_at: Optional[Callable[[List["Item"]], int]] = None  # where the cursor starts in the sub-menu

    def text(self) -> str:
        return self.label() if callable(self.label) else self.label


@dataclass
class Frame:
    title: str
    items: List[Item]
    cursor: int = 0


@dataclass
class Menu:
    stack: List[Frame] = field(default_factory=list)

    @property
    def open(self) -> bool:
        return bool(self.stack)

    @property
    def frame(self) -> Frame:
        return self.stack[-1]

    def start(self, title: str, items: List[Item]) -> None:
        """Open the menu at the top level."""
        self.stack = [Frame(title, items)]

    def close(self) -> None:
        self.stack = []

    def down(self) -> None:
        """Move the cursor to the next item, wrapping around at the bottom."""
        f = self.frame
        f.cursor = (f.cursor + 1) % len(f.items)

    def back(self) -> None:
        """Up one level (from the top level: close the menu)."""
        self.stack.pop()

    def select(self) -> Optional[str]:
        """Open the item's sub-menu, or run its action and do what it asks."""
        item = self.frame.items[self.frame.cursor]
        if item.children:
            kids = item.children()
            if not kids:
                return STAY                  # an empty list can't be shown: stay here
            cursor = item.start_at(kids) if item.start_at else 0
            self.stack.append(Frame(item.text().split(":")[0], kids, cursor))
            return STAY
        result = item.action() if item.action else STAY
        if result == BACK:
            self.back()
        elif result == CLOSE:
            self.close()
        return result

    def view(self):
        """(title, labels, which have a sub-menu, cursor): what render.menu() draws."""
        f = self.frame
        return f.title, [i.text() for i in f.items], [i.children is not None for i in f.items], f.cursor


def confirm(question: str, on_yes: Callable[[], Optional[str]]) -> Callable[[], List[Item]]:
    """A Yes/No sub-menu. 'No' is first so a stray double tap is harmless."""
    return lambda: [Item("No, go back", action=lambda: BACK), Item(question, action=on_yes)]
