# 07 · How it works

```
 you type `ls | grep txt`
        │
        ▼
 bash ── PROMPT_COMMAND runs __pet_hook ──► ~/.local/state/pet/commands.log
                                                │  "1733412000  0  p  ls grep"
                                                ▼
 pet-screen.service (Python, as root) ── PetEngine ──► ~/.local/state/pet/state.json
   │   every minute: Pi health, music, time passes             (the pet's "brain")
   │
   ├──► e-ink screen (SPI)
   ├──◄ PiSugar button ◄── pisugar-server ◄── battery chip (I²C)
   ├──► MPD (as you) ──► PipeWire ──► headphones
   └──◄ `pet name Mochi` (through the same socket as the button)
```

## The programs

| Program | Runs as | Job | Look at it |
|---|---|---|---|
| `pet-screen` | root | The pet, the screen, the menu | `systemctl status pet-screen` |
| `mpd` | you | Plays music | `systemctl --user status mpd` |
| `pisugar-server` | root | Talks to the battery, runs the button commands | `systemctl status pisugar-server` |

Each one is a **systemd service**: systemd starts it when the Pi boots and
restarts it if it crashes. [Mission 9](../missions/09-services.md) is all about them.

The whole reference (every file, rule, lesson and command): [the handbook](handbook.md).
The hardware, and design decisions: [architecture.md](architecture.md).

## How the pet hears you

When bash is about to show you a new prompt, it first runs whatever is in the
variable `PROMPT_COMMAND`. We put a small function there, `__pet_hook`. It:

1. asks bash's history for the last command (`history 1`),
2. skips it if it's the same history number as last time (empty Enter, or a
   command starting with a space, which bash leaves out of history),
3. keeps only the **command names** of each part of the line, so
   `sudo apt install cowsay && cowsay hi > out.txt` becomes `apt cowsay`
   (anything inside quotes is ignored, so `echo "a | b"` is just `echo`),
4. writes one line: time, exit code, flags (`p` pipe, `r` redirect, `s` sudo), names.

Read it yourself: `less /etc/pi-pet/pet-hook.bash`. It's loaded by a line at the
end of `/etc/bash.bashrc` and `~/.bashrc`. Remove those lines and the pet goes deaf.

## The pet's brain

```bash
cat ~/.local/state/pet/state.json
```

It's **JSON**, a common way to store data as text. Only the screen program
writes it (so two programs never fight over it). When you run `pet name`, the
`pet` command sends a message to the screen program, which changes the brain and saves it.

## The code

| File | What it does |
|---|---|
| `pipet/pet/rules.toml` | All the game numbers: how fast it gets hungry, how much food a command gives... |
| `pipet/pet/curriculum.toml` | The commands it craves, with hints |
| `pipet/pet/rules.py` | Reads `rules.toml` and `curriculum.toml`, and says which line is wrong if there's a typo |
| `pipet/pet/state.py` | What the brain holds (`state.json`) |
| `pipet/pet/model.py` | The rules in code: eating, time passing, levels, fainting |
| `pipet/pet/achievements.py` | The badges, one line each |
| `pipet/pet/mood.py` | Picks the face and what it says |
| `pipet/pet/faces.py` | The faces |
| `pipet/pet/sources.py` | Reads the command log, the Pi's temperature, memory, processes... |
| `pipet/pet/rescue.py` | Builds the rescue puzzles |
| `pipet/pet/engine.py` | Glues it together and saves the brain |
| `pipet/ui/render.py` | Draws every screen (start here to change how things look!) |
| `pipet/ui/app.py` | The screen program: buttons, timers, redrawing |
| `pipet/ui/menu_tree.py` | What's in the menu, and what each item does |
| `pipet/ui/player.py` | Talks to MPD |
| `pipet/pisugar.py` | Battery |
| `pipet/ui/system.py` | Pi health, IP address, router and MAC address (only reads them), reboot and power off, for the screen |
| `pipet/cli.py` | The `pet` command |
| `config/shell/pet-hook.bash` | The shell hook |
| `scripts/` | The setup scripts that made this SD card, plus `update.sh` (get the newest version) and `reset-pet.sh` (start over) |
| `tests/` | Checks that run on any computer: `python3 -m unittest discover -s tests -t .` |
| `.github/` | The questions GitHub asks when you open a pull request or an issue ([Mission 13](../missions/13-teamwork.md)) |

## Where the Pi's health comes from

Linux shows a lot of what's going on as **files**, even though they're not on the SD card:

```bash
cat /sys/class/thermal/thermal_zone0/temp   # CPU temperature, in thousandths of °C
cat /proc/loadavg                           # how busy (1, 5 and 15 minute averages)
grep MemAvailable /proc/meminfo             # free memory
ls /proc                                    # every number is a running process!
cat /proc/uptime                            # seconds since boot
vcgencmd get_throttled                      # 0x0 = power is fine
```

## Why the screen doesn't update instantly

E-ink is slow and flashes on a full refresh. So the screen program only redraws
when something changed, at most every 3 seconds (except button presses, which
redraw right away), and uses quick *partial* refreshes, with a full one every
20 to clean up ghosting. The pet's speech changes every few minutes, not every second.

## Changing things

Change code in `~/pi-pet`, then `sudo systemctl restart pet-screen`. To see
screens without touching the e-ink: `pet preview ~/preview` draws them all as
pictures (open them in the file manager). If you break something:
`journalctl -u pet-screen -n 30` shows the error, and `git diff` shows what you changed.
