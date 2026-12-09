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
[stats.food]                 # a [section]: everything below is about the food stat
max = 100                    # name = value
decay_per_hour = 4           # full -> empty in about a day

[gains.new_command]          # what a command it has never tasted gives it
food = 10
fun = 5
xp = 10
```

`#` starts a **comment**: an explanation for people, which the program skips.
Every setting in this file has a comment saying what it does. Read them!

The file has two big parts:
- **`[stats.…]`**: the bars on the screen (food, fun), how full they start and how fast they go down.
- **`[gains.…]`**: everything that can happen to the pet, and how much each one gives.
  A minus takes some away: `fun = -5`.

## Change something

Pick one and change the number:

| Setting | In | What changes |
|---|---|---|
| `decay_per_hour` | `[stats.food]` | how fast it gets hungry |
| `food` | `[gains.new_command]` | how big a meal a brand-new command is |
| `fun` | `[gains.music_per_hour]` | how much it enjoys music |
| `bored_after_minutes` | `[music]` | how long it puts up with music while you don't type anything |
| `night_start` / `night_end` | `[sleep]` | its bedtime (24-hour clock) |
| `starving_hours` | `[faint]` | how long it can go hungry before it faints |

Save, then restart the screen, so it reads the file again:

```bash
sudo systemctl restart pet-screen
journalctl -u pet-screen -n 10
```

If the pet doesn't come back, the journal ([Mission 09](09-services.md)) says why.
Usually it's a typo: a missing `=`, or a letter where a number should be. The
message says where: a line number (`Invalid value (at line 14, column 18)`), or the
section and the setting (`rules.toml: [stats.food] decay_per_hour must be a number, not 'four'`).

## Give it a new stat

Your pet can have more than food and fun. Copy the `[stats.fun]` section and give
it a new name:

```toml
[stats.energy]
label = "NRG"                # short: it has to fit on the screen
max = 100
start = 80
decay_per_hour = 2
```

Then say what fills it up: add a line to one of the `[gains.…]` sections that are
already there (a section can only appear once in the file):

```toml
[gains.known_command]
food = 1
energy = 1                   # new line: every command gives it a bit of energy
```

Restart the screen: a third bar appears on the home screen, and `pet` shows it too.
Your pet keeps everything else it knows; the new stat starts at `start`.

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
