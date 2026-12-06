# Mission 10 · Change the rules

**Goal:** edit a config file and change how your pet behaves.

A **config file** ("configuration") is a text file full of settings that a program
reads when it starts. Most of Linux is set up this way: change a line, restart the
program, and it behaves differently. No programming needed.

All the pet's game numbers live in one file:

```bash
cd ~/pi-pet
nano pipet/pet/rules.toml
```

`~/pi-pet` is the pet's code, and it's yours to change.

## Editing in nano

| Key | Does |
|---|---|
| arrow keys | move around |
| type | write where the cursor is. **Backspace** deletes |
| **Ctrl+O**, then Enter | save ("write **O**ut") |
| **Ctrl+X** | quit (it asks to save if you forgot) |
| **Ctrl+W** | search ("**W**here is") |
| **Ctrl+K** / **Ctrl+U** | cut a whole line / paste it |

The bottom two lines always show the shortcuts. `^` means Ctrl, so `^X` is Ctrl+X.

## Reading the file

The file is written in **TOML**, a simple settings format:

```toml
[food]                       # a [section]: everything below is about food
max = 100                    # name = value
decay_per_hour = 4           # full -> empty in about a day
```

`#` starts a **comment**: an explanation for people, which the program skips.
Every setting in this file has a comment saying what it does. Read them!

## Change something

Pick one and change the number:

| Setting | In | What changes |
|---|---|---|
| `decay_per_hour` | `[food]` | how fast it gets hungry |
| `new_command` | `[food]` | how big a meal a brand-new command is |
| `bored_after_music_minutes` | `[fun]` | how long it puts up with music while you don't type anything |
| `night_start` / `night_end` | `[sleep]` | its bedtime (24-hour clock) |
| `starving_hours` | `[faint]` | how long it can go hungry before it faints |

Save, then restart the screen, so it reads the file again:

```bash
sudo systemctl restart pet-screen
journalctl -u pet-screen -n 10
```

If the pet doesn't come back, the journal ([Mission 09](09-services.md)) says why.
Usually it's a typo: a missing `=`, or a letter where a number should be.

## Teach it new commands

The list of commands the pet craves is in another TOML file:

```bash
nano pipet/pet/curriculum.toml
```

Each `[[tier]]` is a group of commands, easiest first. As your pet levels up, it
unlocks the next group. Each line inside is one command:

```toml
{ name = "cowsay", hint = "a talking cow", try = "cowsay moo" },
```

`name` is the command, `hint` is what the pet says about it, `try` is an example.
Copy a line, change it to a command you like (from [Mission 05](05-install-programs.md)
maybe?), save, and restart the screen.

## Undo

Made a mess? git ([Mission 12](12-git.md)) remembers how the file was:

```bash
git diff pipet/pet/rules.toml       # what did I change? (- old line, + new line)
git restore pipet/pet/rules.toml    # put it back how it was
```

**You learned:** config files, nano, TOML, comments, restarting a service after a
change, undoing with git.
