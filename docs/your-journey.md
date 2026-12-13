# Your journey starts here

This little box is a real computer. It runs **Linux**, the same kind of system that
runs most of the internet, every Android phone, smart TVs and the Mars helicopter.
Almost everything on it can be done by typing commands, and that's what you're
going to learn: not by reading a textbook, but by playing.

The pet on the screen is your guide. It gets hungry for commands it has never
tried, so it keeps nudging you to learn something new. Once you don't need it any
more, you can switch it off and use the Pi for your own projects. That's the goal.

## How to learn this stuff

- **Break things.** You can't hurt the Pi by typing the wrong thing in your own
  folders. Errors are normal: everyone who's good at this has seen thousands.
- **Read the error.** It usually says exactly what's wrong. `No such file or directory`
  means a typo in a name. `Permission denied` means you're not allowed (yet).
- **Ask the computer.** `man ls` is the manual for `ls` (press `q` to leave).
  `ls --help` is the short version.
- **Search it.** Copy the exact error message into a search engine. Someone has
  had it before you, promise.
- **Keep notes.** A file like `~/notes.txt` with commands you liked. Future you will
  thank you.
- **Save your work.** Once you start changing the code, use git
  ([Mission 12](../missions/12-git.md)) so you can always go back, and share what you
  make on GitHub ([Mission 13](../missions/13-teamwork.md)).

**Two rules for staying safe:**
1. `sudo` means "do this as the boss". The computer stops asking "are you sure?".
   Only use it when you know why.
2. Never paste commands from the internet that you don't understand, especially
   ones with `sudo` or ones that look like `curl ... | bash`. Look each part up first.

## Your path

No rush, and no tests. These are only suggestions. Lost? Type `pet mission`: it shows
which mission you're on and what's left in it. The pet notices when you finish one.

| When | What |
|---|---|
| Day 1 | [Put it together](01-assembly.md), [hatch day](hatch-day.md), [Mission 01](../missions/01-say-hi.md) |
| First week | Missions [02](../missions/02-feed-it.md) to [04](../missions/04-pipes.md): moving around, the pet's brain, pipes. Read [03 Meet your pet](03-meet-your-pet.md) and [04 Music](04-music.md) |
| Second week | Missions [05](../missions/05-install-programs.md) to [08](../missions/08-pi-doctor.md): installing things, your first script, music from the terminal, the Pi's health |
| After that | Missions [09](../missions/09-services.md) to [14](../missions/14-your-network.md): services, changing the pet's rules and face, git, teamwork on GitHub, networks |
| When you're ready | [Mission 15](../missions/15-a-fixed-address.md): your router, and an address that never changes |
| Then | Pick a project below. That's where it gets really fun |

If something stops working: [06 Recovery](06-recovery.md). Curious how it all works
inside: [07 How it works](07-how-it-works.md), and the full reference,
[the handbook](handbook.md).

## What can this Pi do?

First, what's inside, compared to a phone:

| | This Pi (Raspberry Pi 3) | A normal phone |
|---|---|---|
| Brain (CPU) | 4 cores, 1.2 GHz (1.4 on a 3B+) | 8 cores, 2-3 GHz |
| Memory (RAM) | 1 GB | 4-12 GB |
| Storage | the microSD card | 64-256 GB |

So it's **slow at big things** but **great at small things that run all the
time**, for very little power. It never gets tired of doing the same job 24 hours a
day. The pet and the music player together use well under a tenth of its memory,
so there's plenty left for your own projects.

### Projects that work great

**With what's in the box**
- **Your own e-ink dashboard**: the weather (`curl wttr.in`), a countdown to your
  birthday, a quote of the day, your to-do list. You already have the code that draws on
  the screen: `pipet/ui/render.py`.
- **A study timer**: tap the button to start 25 minutes of focus, the screen counts
  down, music pauses when it's break time.
- **Internet radio**: MPD can play radio stations from the internet:
  `mpc add <stream address>` then `mpc play`.
- **A Bluetooth speaker system**: connect a Bluetooth speaker from the desktop and
  send the music there.
- **Your own website** that friends at home can open in their browser. Start with
  `python3 -m http.server`, then build a real one in Python with Flask.
- **A chat bot** for Discord or Telegram, written in Python, online 24/7.
- **A text adventure game** in Python, played in the terminal.

**With a few cheap extra parts**

The first two use the Pi's pins, which the screen covers. You'd connect the
screen with jumper wires instead (it only needs a few of the pins), or take it off for a while.
- **A weather station**: a temperature and humidity sensor (like a BME280)
  connects with 4 wires to the same bus the battery uses (I²C). Log the readings
  every hour (Mission 09's timer!) and make a graph.
- **Lights and buttons**: LEDs, buzzers, buttons, using the GPIO pins with the
  Python library `gpiozero`.
- **A time-lapse camera**: a Raspberry Pi Camera Module plugs into its own slot
  (not the pins). Film a plant growing, or the sky for a whole day.
- **A retro game console**: with an HDMI screen and a USB controller, emulators
  run older consoles like the NES, SNES and Game Boy well.

### What it's too small for

Being honest so you don't get frustrated:
- Modern 3D games, or a Minecraft Java server: not enough memory.
- Video editing: far too slow.
- Running AI chatbots on the Pi itself: they need many GB of memory. (Talking to
  one on the internet from a Python script is fine!)
- Lots of browser tabs at once: it will get very slow. Close tabs you're not using.

If it ever feels slow, check what's using it: `htop` (Mission 08). The pet will tell
you too: it gets dizzy when memory runs low.

## When you're ready to move on from the pet

You don't have to delete anything. Stop it with
`sudo systemctl disable --now pet-screen`. The music keeps playing, the battery
still protects itself, and the screen and button are free for your own program.
Turn it back on any time with `sudo systemctl enable --now pet-screen`. The full
map of how everything connects is in [architecture.md](architecture.md).

Have fun. Break things. Fix them. That's the whole trick.
