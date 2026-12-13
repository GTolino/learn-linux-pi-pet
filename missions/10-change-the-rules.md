# Mission 10 · Change the rules

**Goal:** edit config files: change how your pet behaves, and how your own terminal
behaves.

**You'll need:** [Mission 02](02-feed-it.md) (nano, `cp`), [Mission 09](09-services.md)
(restarting a service, the journal).

A **config file** ("configuration") is a text file full of settings that a program
reads when it starts. Most of Linux is set up this way: change a line, restart the
program, and it behaves differently. No programming needed.

All the pet's game numbers live in one file. Make a backup copy first, so you can
always go back (see **Undo** below), then open it in nano ([Mission 02](02-feed-it.md)):

```bash
cd ~/pi-pet
cp pipet/pet/rules.toml ~/rules-backup.toml
nano pipet/pet/rules.toml
```

`~/pi-pet` is the pet's code, and it's yours to change. In nano, **Ctrl+W** searches,
which helps in a long file.

## Reading the file

The file is written in **TOML**, a simple settings format:

```toml
[stats.food]                 # a [section]: everything below is about the food stat
max = 100                    # name = value
decay_per_hour = 2           # full -> empty in about two days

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

Save, then restart the screen, so it reads the file again. Wait ten seconds (it takes
a moment to start), then read its messages:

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
cp pipet/pet/curriculum.toml ~/curriculum-backup.toml    # a backup first, like before
nano pipet/pet/curriculum.toml
```

Each `[[tier]]` is a group of commands, easiest first. As your pet levels up, it
unlocks the next group. Each line inside is one command:

```toml
{ name = "cowsay", hint = "a talking cow", try = "cowsay moo" },
```

`name` is the command, `hint` is what the pet says about it, `try` is an example.
Copy a line to the **top** of the first `[[tier]]` (the pet suggests the first few it
hasn't tasted, so a line at the end may never come up), change it to a command you like (from [Mission 05](05-install-programs.md)
maybe?), save, and restart the screen.

(There's a third file like these: `pipet/pet/missions.toml` says which commands prove
you've done each mission. That's how `pet mission` knows where you are.)

## Undo

Made a mess? Put your backup back, and restart:

```bash
diff ~/rules-backup.toml pipet/pet/rules.toml   # what did I change? (< old line, > new line)
cp ~/rules-backup.toml pipet/pet/rules.toml     # put it back how it was
cp ~/curriculum-backup.toml pipet/pet/curriculum.toml   # the same for the other file
sudo systemctl restart pet-screen
```

[Mission 12](12-git.md) gives you a much better undo: git remembers *every* version of
every file, without backup copies.

## Your own terminal's config: .bashrc

Your terminal has a config file too. Every time you open a terminal, bash reads
`~/.bashrc` (the hidden file from [Mission 03](03-find-its-brain.md)) and runs what's in it.
Lines you add at the end change your terminal from then on.

**Aliases: your own short commands.**

```bash
alias ll='ls -l'       # ll now means ls -l
ll
alias                  # list every alias (bash already has a few)
```

An alias typed like that is forgotten when you close the terminal. To keep it, put it
in `.bashrc`:

```bash
cp ~/.bashrc ~/bashrc-backup
nano ~/.bashrc
```

Go to the very end (**Ctrl+End**, or **Alt+/**). The last line says `pi-pet: lets your
pet see your commands`: leave it alone, or your pet goes deaf. Under it, add:

```bash
# my aliases
alias ll='ls -l'
alias top10='cut -f4 ~/.local/state/pet/commands.log | tr " " "\n" | sort | uniq -c | sort -n | tail'
```

Save, exit, then load the file again without opening a new terminal:

```bash
source ~/.bashrc       # "run this file in my terminal, now"
top10                  # the long pipe from Mission 04, in one word
```

**Your prompt.** The `yourname@pi-pet:~ $` part is a setting too, called `PS1`. Try it
for this terminal only:

```bash
PS1='[\t] \w $ '      # \t = the time, \w = the folder you're in
```

Like it? Add the same line to `.bashrc`. Don't like it? Open a new terminal, or `source
~/.bashrc`, and it's back. Broke `.bashrc`? `cp ~/bashrc-backup ~/.bashrc`.

**You learned:** config files, TOML, comments, restarting a service after a change,
backups with `cp`, `diff`, `~/.bashrc`, `alias`, `source`, the prompt `PS1`.

**Go further:** Shotts, [*The Linux Command Line*](https://linuxcommand.org/tlcl.php),
chapters 11 "The Environment" and 13 "Customizing the Prompt". And MIT's Missing
Semester, [Command-line Environment](https://missing.csail.mit.edu/2020/command-line/),
the "Aliases" and "Dotfiles" parts.
