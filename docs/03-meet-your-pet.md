# 03 · Meet your pet

![](img/01-pet-happy.png)

| Where | What it shows |
|---|---|
| Top bar | How the Pi is doing: temperature, CPU use, number of processes, time since it started (**UP**), battery |
| Left | The pet's face, its name and level (**LV**) |
| Right | What it's saying: reactions, tips, commands it wants to try |
| Bars | **FOOD** and **FUN**, and how many commands it knows |
| Bottom | The song that's playing |

## The egg

A brand-new pet is an **egg**. It doesn't get hungry or bored, and until it hatches
it tells you how to reach it: plug the cable into the router, then the `ssh` line to
type on your laptop, then to give it Wi-Fi. **It hatches on the first command you type
once the Pi is on Wi-Fi.** That way you can always reach it without the cable.
([Hatch day](hatch-day.md) walks you through it.) Starting over with
`./scripts/reset-pet.sh` gives you a new egg.

![](img/22-egg-ssh.png)

## What it eats

| You do | It gets |
|---|---|
| A command it has **never tasted** | +10 food, +5 fun, +10 XP. It gets excited |
| A command it knows | +1 food (but the same one again within 10 minutes: nothing) |
| A pipe `\|` or redirect `>` | +3 food bonus |
| A command that doesn't exist (typo!) | Nothing. It's confused, see below |
| Start a program that keeps running (like `htop`) for a minute | +2 fun |
| Play music | Fun goes up slowly, up to 60 |

It can eat at most 50 food per hour, so typing `ls` a hundred times doesn't
work. **Variety** is what it wants. Food goes down by itself, about 2 per hour
(1 at night).

## Moods

| | | When |
|---|---|---|
| ![](img/02-pet-new-command.png) | excited | You ran something new |
| ![](img/03-pet-level-up.png) | proud | Level up or achievement |
| ![](img/04b-pet-mission-done.png) | proud | You finished a mission. `pet mission` shows the next one. When one command does several things at once (new, a badge, a level, a mission), they share one bubble, most important first |
| ![](img/04-pet-confused.png) | confused | *command not found*. Every command ends with an **exit code**: 0 means OK, 127 means "I don't know this command". Check the spelling, or try `type name` |
| ![](img/05-pet-hungry.png) | hungry | FOOD under 20. It tells you what it wants to eat |
| ![](img/07-pet-bored.png) | bored | Two hours of music and no commands |
| ![](img/06-pet-hot.png) | hot / sick | The **Pi** isn't well: too hot, power too weak, SD card full, memory full, battery low. It tells you which command shows the problem |
| ![](img/08-pet-sleeping.png) | sleeping | At night (23:00–07:00), 10 minutes after the last thing you did, unless music plays. Any command or button wakes it |

## Levels and cravings

XP comes from new commands, achievements, and each day you use the terminal.
Every two levels it unlocks a new group of commands to crave:

1. **Exploring**: `pwd`, `ls`, `cd`, `cat`, `man`...
2. **Files**: `mkdir`, `cp`, `mv`, `nano`, `head`, `tail`...
3. **Searching & pipes**: `grep`, `find`, `sort`, `uniq`...
4. **The system**: `htop`, `ps`, `kill`, `free`, `systemctl`, `journalctl`, `sudo`, `apt`...
5. **Network & scripts**: `ip`, `ping`, `curl`, `ssh`, `chmod`, `git`...

Commands that a later mission teaches wait for that mission, so the pet never gives the
next mission away. See them with `pet tips`, or on the screen: hold the button → **Pet › What to try next**.
The whole list is in `pipet/pet/curriculum.toml`. You can add your own!

## Fainting

If FOOD stays at 0 for a whole day (so after about three days without you), the pet **faints** (×_×). Music still works,
but it can't eat until you rescue it. It hides its *heart code* somewhere in
your home folder, in `~/.pet`, and the screen gives you a hint:

![](img/09-pet-fainted.png)

The puzzle uses what you've been learning, so it gets harder as it levels up:
a hidden file, a maze of folders, a long diary to `grep`, a forest to `find` in,
a wall of words to count with a pipe. When you find the code:

```bash
pet revive kiwi-42
```

## The `pet` command

```bash
pet                  # how is it doing? (face, food, fun, what it wants)
pet name Mochi       # give it a name (up to 12 letters)
pet learned          # every command it has tasted
pet tips             # what to try next
pet mission          # which mission you're on, and what's left in it
pet badges           # achievements
pet revive CODE      # rescue it
```

## The button

| | Tap | Double tap | Hold |
|---|---|---|---|
| Pet screen | play / pause | next song | open the menu |
| Menu | move down | choose | back |
| Message | back | back | back |

Hold the button → **Pet ›** for stats, the commands it knows, what to try next,
and achievements. **System › Pi health** shows the Pi's vitals in detail.
The menu closes by itself after 30 seconds.
