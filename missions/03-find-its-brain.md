# Mission 03 · Find its brain

**Goal:** find where the pet keeps its memories, read files without opening them in an
editor, and watch it eat in real time.

**You'll need:** [Mission 02](02-feed-it.md).

## Hidden files

Files and folders whose name starts with a `.` are **hidden**. They're not secret,
just tidied away: programs keep their settings in them so your home folder doesn't
get cluttered. `ls` doesn't show them, `ls -a` ("all") does.

```bash
cd                    # home
ls                    # the normal view
ls -a                 # now with the hidden ones
```

Things you'll spot:

| Name | What it is |
|---|---|
| `.` and `..` | not real folders: `.` means "this folder", `..` means "the one above" |
| `.bashrc` | settings for **bash**, the program that reads what you type in the terminal |
| `.config/` | settings of other programs (your music player's are in `.config/mpd`) |
| `.local/` | data programs keep for you, like the pet's brain |

Go in:

```bash
cd .local/state/pet   # three folders down in one go
ls -l
file *                # "what kind of file is each one?"
```

`file` looks *inside* a file to tell you what it is (text, JSON, a picture, a program),
whatever its name says. On Linux the `.txt` or `.json` at the end of a name is only a
hint for people.

## Two files

**`commands.log`** is what the pet heard. Show the first and the last lines:

```bash
head commands.log        # the first 10 lines: the oldest
tail commands.log        # the last 10 lines: the newest
tail -n 3 commands.log   # only the last 3 (-n = "number of lines"; head has it too)
```

`head` and `tail` are how you peek at long files, like logs, without printing all of
them. (Your pet may already say *Mission 03 done!* Keep going: the best part is below.)

Each line has four parts, separated by **tabs**:

```
1796508191   0   p   ls grep
```

| Part | Means |
|---|---|
| `1796508191` | **when**, in **Unix time**: seconds since 1 January 1970. Computers count time like this because it's just one number |
| `0` | the **exit code** ([Mission 01](01-say-hi.md)): 0 = worked, 127 = command not found, 130 = you stopped it with Ctrl+C |
| `p` | flags: `p` = used a pipe, `r` = a redirect ([Mission 04](04-pipes.md)), `s` = sudo ([Mission 05](05-install-programs.md)). Empty when there's none |
| `ls grep` | the names of the commands. Only the names: never what you typed after them, so your messages and passwords stay private |

Try it: turn the time into a date with `date -d @1796508191` (`-d` means "show this date
instead of now", and `@` means "it's Unix time"). Then try the first number of a line from
your own log.

**`state.json`** is its brain:

```bash
cat state.json
```

It's long: scroll up to see the top (mouse wheel, or **Shift+PgUp**), or read it page by
page with `less state.json` (Space for the next page, **q** to quit).

It's written in **JSON**, a very common way of storing data as text. `{ }` holds
named values (`"name": "Mochi"`), and they can go inside each other
(`"stats": {"food": 63.2, "fun": 51.0}`). `[ ]` holds lists (`"active_days": ["2026-12-24", ...]`).
Can you find its name? Its food? The commands it knows? (That's `known`. `recent` is only
what you typed lately.)

**Look, don't touch.** Only the pet's screen program writes this file: after every
command, and once a minute. Editing it by hand doesn't work (the screen writes over it),
and a broken brain means the pet starts again as an egg. Don't delete `commands.log`
either: you'll need its history in Mission 04.

## Watch it eat, live

Open **two** terminals side by side (from a laptop: open a second window and `ssh` in
again). In the first one:

```bash
tail -f ~/.local/state/pet/commands.log
```

`-f` means "follow": instead of printing the end and stopping, `tail` keeps waiting
and shows every new line as it arrives.

In the second terminal, run some commands. Each one appears in the first terminal
as soon as it finishes. (The same command twice in a row only shows once.) When you're
done, go back to the first one and press **Ctrl+C** to stop `tail -f`. Then look at its
line: `tail -n 1 ~/.local/state/pet/commands.log`. The second part is exit code **130**:
"stopped with Ctrl+C".

## Challenges

- When did your pet hatch? Find `born` in `state.json` and turn it into a date.
- Type a command with a **space before it**, like ` echo shh`. Does it show up in the log?
  That's how you keep something out of it.
- Read the program that writes the log:
  ```bash
  less /etc/pi-pet/pet-hook.bash
  ```
  `less` shows a long file one page at a time. Use the same keys as `man`, and **q** to quit.
  The lines starting with `#` explain what it does.

**You learned:** hidden files, `ls -a`, `.` and `..`, `file`, `head`, `tail`, `tail -f`,
`less`, JSON, Unix time, exit code 130.

**Go further:** Shotts, [*The Linux Command Line*](https://linuxcommand.org/tlcl.php)
(free book), chapter 3, "Exploring the System" (`ls`, `file`, `less`).
