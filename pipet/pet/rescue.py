"""When the pet faints, it hides its "heart code" somewhere in ~/.pet.
Find the code with terminal commands, then:  pet revive CODE

The puzzle gets harder as the pet levels up, so it always practises
something you've been learning:

    level 1-2   a hidden folder          ls -a, cat
    level 3-4   a maze of folders        cd, ls
    level 5-6   a long diary             grep
    level 7-8   a forest of files        find
    level 9+    a wall of words          sort | uniq -c | sort -n
"""
import os
import random
import shutil
from pathlib import Path
from typing import Optional, Tuple

WORDS = ["kiwi", "mango", "pixel", "orbit", "comet", "tiger", "lemon", "rocket", "panda",
         "nova", "echo", "maple", "cocoa", "berry", "otter", "cloud", "ember", "lotus"]
MARKER = ".pi-pet-puzzle"          # we only ever delete a ~/.pet that has this file in it


def _code(rng: random.Random) -> str:
    return f"{rng.choice(WORDS)}-{rng.randint(10, 99)}"


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def clear(folder: Path) -> None:
    """Delete a puzzle folder, but only one we made (it has the MARKER file)."""
    if (folder / MARKER).exists():
        shutil.rmtree(folder)


def create(level: int, folder: Path, owner: Optional[Tuple[int, int]] = None,
           rng: Optional[random.Random] = None) -> dict:
    """Hide a new puzzle for this level. Returns {code, hint, kind, folder}."""
    rng = rng or random.Random()
    clear(folder)
    if folder.exists():   # a ~/.pet that isn't ours: never touch it, use a different place
        folder = folder.with_name(".pet-rescue")
        clear(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / MARKER).write_text("Made by pi-pet's rescue puzzle. Safe to delete.\n")
    code = _code(rng)
    home_rel = "~/" + folder.name

    if level <= 2:
        _write(folder / "heart", f"My heart code is: {code}\n")
        hint = f"My heart is in hidden folder {home_rel} (`ls -a`, `cat`)."
        kind = "hidden"
    elif level <= 4:
        path = folder / "maze"
        for depth in range(3):
            doors = rng.sample(["left", "right", "up", "down", "north", "south"], 3)
            for d in doors[1:]:
                _write(path / d / "note", "Not here! Go back with: cd ..\n")
            path = path / doors[0]
        _write(path / "heart", f"You found me! My heart code is: {code}\n")
        hint = f"My heart is deep in {home_rel}/maze. `cd` + `ls`!"
        kind = "maze"
    elif level <= 6:
        lines = [f"Day {i}: {rng.choice(WORDS)} {rng.choice(WORDS)} {rng.choice(WORDS)}." for i in range(400)]
        lines.insert(rng.randint(50, 350), f"Day ???: my heart code is {code}")
        _write(folder / "diary.txt", "\n".join(lines) + "\n")
        hint = f"My code is in {home_rel}/diary.txt. `grep` heart!"
        kind = "grep"
    elif level <= 8:
        trees = []
        for i in range(25):
            d = folder / "forest" / rng.choice(WORDS) / f"tree{i}"
            _write(d / "leaf.txt", "just a leaf\n")
            trees.append(d)
        _write(rng.choice(trees) / "heart.txt", f"My heart code is: {code}\n")
        hint = f"A heart.txt is under {home_rel}/forest. `find` it!"
        kind = "find"
    else:
        code = rng.choice(WORDS)
        words = [w for w in WORDS if w != code]
        beats = [rng.choice(words) for _ in range(600)] + [code] * 120
        rng.shuffle(beats)
        _write(folder / "beats.txt", "\n".join(beats) + "\n")
        hint = f"Code = top word in {home_rel}/beats.txt (`sort | uniq -c`)"
        kind = "pipe"

    if owner:
        for p in [folder, *folder.rglob("*")]:
            try:
                os.chown(p, *owner)
            except OSError:
                pass
    return {"code": code, "hint": hint, "kind": kind, "folder": str(folder)}


def check(rescue: Optional[dict], answer: str) -> bool:
    """Is this the right heart code? (Capitals don't matter.)"""
    return bool(rescue) and answer.strip().lower() == rescue["code"].lower()


def is_in_place(rescue: Optional[dict]) -> bool:
    """Is the puzzle still there to be solved? (~/.pet may have been deleted.)"""
    return bool(rescue) and (Path(rescue.get("folder", "")) / MARKER).exists()
