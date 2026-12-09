# Mission 03 · Find its brain

**Goal:** find where the pet keeps its memories, and watch it eat in real time.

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
```

## Two files

**`commands.log`** is what the pet heard. Show the last lines with `tail`:

```bash
tail commands.log     # the last 10 lines
tail -n 3 commands.log   # only the last 3 (-n = "number of lines")
```

Each line has four parts, separated by **tabs**:

```
1796508191   0   p   ls grep
```

| Part | Means |
|---|---|
| `1796508191` | **when**, in **Unix time**: seconds since 1 January 1970. Computers count time like this because it's just one number |
| `0` | the **exit code** ([Mission 01](01-say-hi.md)): 0 = worked |
| `p` | flags: `p` = used a pipe, `r` = a redirect ([Mission 04](04-pipes.md)), `s` = sudo ([Mission 05](05-install-programs.md)). Empty when there's none |
| `ls grep` | the names of the commands. Only the names: never what you typed after them, so your messages and passwords stay private |

**`state.json`** is its brain:

```bash
cat state.json
```

It's written in **JSON**, a very common way of storing data as text. `{ }` holds
named values (`"name": "Mochi"`), and they can go inside each other
(`"stats": {"food": 63.2, "fun": 51.0}`). `[ ]` holds lists (`"active_days": ["2026-12-24", ...]`).
Can you find its name? Its food? The commands it knows?

Only the pet's screen program writes this file, about once a minute. (Editing it by
hand while the screen is running doesn't work: the screen writes over it.)

## Watch it eat, live

Open **two** terminals side by side. In the first one:

```bash
tail -f ~/.local/state/pet/commands.log
```

`-f` means "follow": instead of printing the end and stopping, `tail` keeps waiting
and shows every new line as it arrives.

In the second terminal, run some commands. Each one appears in the first terminal
as soon as you press Enter. When you're done, go back to the first one and press
**Ctrl+C** to stop `tail -f`.

## Challenges

- Turn a time from the log into a date: `date -d @1796508191`
  (`-d` means "show this date instead of now", and `@` means "it's Unix time").
- Type a command with a **space before it**, like ` echo shh`. Does it show up in the log?
  That's how you keep something out of it.
- Read the program that writes the log:
  ```bash
  less /etc/pi-pet/pet-hook.bash
  ```
  `less` shows a long file one page at a time. Use the same keys as `man`, and **q** to quit.
  The lines starting with `#` explain what it does.

**You learned:** hidden files, `ls -a`, `.` and `..`, `tail`, `tail -f`, `less`,
JSON, Unix time.
