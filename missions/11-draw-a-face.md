# Mission 11 · Draw a face

**Goal:** change the code: give your pet a new face, and learn to read Python's error
messages.

**You'll need:** [Mission 10](10-change-the-rules.md) (editing, backups, restarting the
screen).

Your pet is written in **Python**, a programming language that's easy to read
(and the most popular one for the Raspberry Pi). All its code is in `~/pi-pet`,
and you're allowed to change all of it.

## Find the faces

```bash
cd ~/pi-pet
ls pipet/pet            # the pet's "brain" code
cp pipet/pet/faces.py ~/faces-backup.py     # a backup first, like in Mission 10
nano pipet/pet/faces.py
```

The faces are in a **dictionary**: a list of `name: value` pairs inside `{ }`.

```python
FACES = {
    "happy":    "(◕‿‿◕)",
    "neutral":  "(◕_◕)",
    ...
}
```

- `FACES` is the dictionary's name. Other files use it to find a face.
- `"happy"` is the mood. The rest of the code asks for `FACES["happy"]`.
- `"(◕‿‿◕)"` is the face: just text, between quotes. Text in quotes is called a **string**.
- Each line ends with a comma. Python needs it between the items.

The text at the top between `"""` is a **docstring**: an explanation for people.

## Change it

Change the `happy` face, for example `"(◕‿‿◕)"` → `"(^‿‿^)"`. Keep the quotes and
the comma! Save with Ctrl+O, quit with Ctrl+X.

Before you touch the real screen, draw every screen as a picture:

```bash
pet preview ~/preview
ls ~/preview
```

`pet preview` draws every screen the pet can show into `.png` image files, in the
folder you give it. Open the folder in the desktop's file manager and look at
them. Happy with it? Put it on the real screen:

```bash
sudo systemctl restart pet-screen
```

The screen program reads the code when it starts, so after every change: restart.

## Check it with the tests

Not every character exists in the screen's font (DejaVu Sans Mono). A missing
one would show as an empty box. The project has **tests**: small programs that
check the real program works. One of them checks every face:

```bash
python3 -m unittest tests.test_pet
```

`python3 -m unittest` means "run Python's test runner", and `tests.test_pet` is the
file `tests/test_pet.py`. You'll see a dot for every test that passed, then:

- `OK`: everything works.
- `FAILED`: the lines above say which test failed and why. Read them: often it's
  `AssertionError` and the face that can't be drawn. (A test about food or rules failing?
  That may be your Mission 10 changes: put `~/rules-backup.toml` back and try again.)

To run **all** the tests (a few take longer):

```bash
/opt/pi-pet/venv/bin/python -m unittest discover -s tests -t .
```

(That's the Python the pet itself uses, which has everything the music tests need.)

## When Python complains: reading a traceback

Sooner or later you'll forget a comma or a quote. Try it on purpose: delete the comma
after your new face, save, and run `pet preview ~/preview`. Python stops with a
**traceback**, its error report:

```
Traceback (most recent call last):
  ...
  File "/home/yourname/pi-pet/pipet/pet/faces.py", line 12
    "neutral":  "(◕_◕)",
             ^
SyntaxError: invalid syntax
```

Read it **from the bottom up**:
1. The last line is **what** went wrong: `SyntaxError` means "this isn't valid Python".
2. Just above: **where**. The file, the line number, and a `^` under the spot. (The
   mistake is often on the line *before*, like a missing comma.)
3. The lines above that are the path Python took to get there. Usually you can skip them.

Put the comma back and run `pet preview ~/preview` again: no traceback.

**Try one line at a time.** Type `python3` on its own to get Python's prompt, `>>>`.
Whatever you type runs straight away:

```python
>>> faces = {"happy": "(^‿^)", "sad": "(;_;)"}
>>> faces["happy"]
'(^‿^)'
>>> len(faces)
2
>>> exit()
```

It's the quickest way to find out what a piece of Python does before you put it in a file.

## Go further

- **A new mood:** add a line to `FACES`, like `"sleepy": "(=_=)",`. Then use it in
  `pipet/pet/mood.py`: each mood is a small function, and the list `MOODS` decides
  which one wins when several apply (the first one in the list).
- **Change the home screen:** `pipet/ui/render.py`, the function `pet_home`. Things
  are placed with numbers: `x` (from the left) and `y` (from the top), in pixels.
  The screen is 250 × 122 pixels. Change a number, `pet preview`, look, repeat.
- **New words:** the `REACTIONS` in `mood.py` are what the pet says when something
  happens. `{d}` is filled in with the detail, like the command's name.
- **A new badge:** `pipet/pet/achievements.py` has one line per badge. Add one, like
  `Achievement("dj", "Played with mpc", uses("mpc")),` then restart. `pet badges` lists them.
- **A new menu item:** `pipet/ui/menu_tree.py` has one method per list in the menu.

Broke it? `cp ~/faces-backup.py pipet/pet/faces.py` puts the file back. Next,
[Mission 12](12-git.md) gives you git, a much better undo, and
[Mission 13](13-teamwork.md) shares your face with the world.

**You learned:** Python files, dictionaries, strings, previewing, tests, tracebacks,
the `>>>` prompt, restarting after a code change.

**Go further:** the official [Python tutorial](https://docs.python.org/3/tutorial/),
especially [Data Structures](https://docs.python.org/3/tutorial/datastructures.html)
(dictionaries) and [Errors and Exceptions](https://docs.python.org/3/tutorial/errors.html).
And MIT's Missing Semester,
[Debugging and Profiling](https://missing.csail.mit.edu/2020/debugging-profiling/).
