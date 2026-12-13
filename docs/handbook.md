# The pi-pet handbook

How the whole thing is put together: the programs, the code, the lessons, and the
commands you'll use to look after it. This isn't a mission and earns no badges. It's
the reference to come back to, for whoever is learning or fixing things.

**Other docs, and when to read them instead:**

| Doc | For |
|---|---|
| [your-journey.md](your-journey.md) | Where to start, and what to do in what order |
| [07-how-it-works.md](07-how-it-works.md) | The short, friendly version of this page |
| [architecture.md](architecture.md) | Hardware wiring, design decisions, the list of past fixes, ideas for later |
| [builder-notes.md](builder-notes.md) | Setting up a Pi from scratch, the scripts, wrapping it as a gift |
| [06-recovery.md](06-recovery.md) | Something is broken: what to try |

---

## 1. The big picture

```
                      ┌──────────────────────── the Pi ───────────────────────────────┐
 you type `ls | wc`   │                                                              │
 ──────────────────► bash ── __pet_hook ──► ~/.local/state/pet/commands.log           │
                      │                        │  one line per command (names only)  │
                      │                        ▼                                      │
 PiSugar button ──► pisugar-server ──► `pet button double` ──► /run/pipet/events.sock │
 `pet name Mochi` ─────────────────────────────────────────────►        │             │
                      │                                                 ▼             │
                      │      pet-screen.service (Python, root)  ◄── MPD (music, you)  │
                      │        PetEngine: eats, levels, badges, missions              │
                      │        Mood: picks the face and the words                     │
                      │        Render: draws 250 × 122 pixels                          │
                      │              │                    │                           │
                      │              ▼                    ▼                           │
                      │        e-ink screen        ~/.local/state/pet/state.json      │
                      │                            (the brain; only this program      │
                      │                             writes it)                         │
                      └───────────────────────────────────────────────────────────────┘
```

Three ideas hold it together:

1. **One owner per thing.** Only `pet-screen` draws on the screen and writes the brain.
   Only `pisugar-server` talks to the battery chip. Only MPD plays music. Everything
   else asks them.
2. **The pet is pure logic.** `pipet/pet/` has no hardware and no screen in it: give it
   commands and a clock, and it answers. That's why it can be tested on a laptop, and
   why days of pet life run in milliseconds in the tests.
3. **Settings are data.** The game numbers, the cravings and the missions are TOML
   files. Changing them is editing, not programming.

## 2. What's where

### In the repository (`~/pi-pet`)

```
pi-pet/
├── README.md               start here: the list of docs and missions
├── pyproject.toml          the Python package: name, dependencies, the `pet` command
├── provision.env.example   copy to provision.env: whose Pi it is (never committed)
├── pipet/                  all the Python code
│   ├── cli.py              the `pet` command
│   ├── config.py           every path, port and timing number in one place
│   ├── events.py           the socket that carries button presses and `pet` requests
│   ├── pisugar.py          talking to pisugar-server (battery, button setup)
│   ├── pet/                the pet: pure logic, no hardware
│   │   ├── rules.toml      the game numbers (Mission 10)
│   │   ├── curriculum.toml the commands it craves, in tiers
│   │   ├── missions.toml   which commands prove each mission is done
│   │   ├── rules.py        reads and checks rules.toml / curriculum.toml
│   │   ├── state.py        PetState: what state.json holds
│   │   ├── model.py        life: eating, time passing, levels, fainting, hatching
│   │   ├── achievements.py the badges, one line each
│   │   ├── missions.py     which mission you're on
│   │   ├── mood.py         the face and words, from the state and the Pi's health
│   │   ├── faces.py        the faces (Mission 11)
│   │   ├── rescue.py       builds the puzzle when it faints
│   │   ├── sources.py      reads commands.log and the Pi's health
│   │   └── engine.py       glue: owns state.json, the only writer
│   └── ui/                 the screen and the button
│       ├── app.py          the main loop: waits for events, redraws
│       ├── render.py       draws every screen (Pillow)
│       ├── menu.py         the one-button menu (pure logic)
│       ├── menu_tree.py    what's in the menu
│       ├── display.py      the real e-ink, or PNG files for `pet preview`
│       ├── player.py       MPD (real) or a fake player for previews
│       ├── system.py       battery, health, IP, reboot (real) or fake
│       └── preview.py      `pet preview`: every screen as a picture
├── config/                 files copied into the system by the scripts
│   ├── shell/pet-hook.bash → /etc/pi-pet/pet-hook.bash
│   ├── systemd/pet-screen.service → /etc/systemd/system/
│   └── mpd/mpd.conf        → ~/.config/mpd/mpd.conf
├── scripts/                setting up and looking after the Pi (section 9)
├── tests/                  the automatic checks (section 9)
├── missions/               the 15 lessons
└── docs/                   everything else, with pictures in docs/img and the
                            printable hatch-day page in docs/print
```

### On the Pi, outside the repository

| Path | What | Who writes it |
|---|---|---|
| `/opt/pi-pet/venv/` | the Python the pet runs with, plus Pillow and python-mpd2. It points at `~/pi-pet` ("editable install"), so code changes take effect after a restart | `scripts/40-app.sh` |
| `/usr/local/bin/pet` | the `pet` command | `scripts/40-app.sh` |
| `/etc/pi-pet/pet-hook.bash` | the shell hook | `scripts/50-shell-hook.sh` |
| `/etc/systemd/system/pet-screen.service` | the screen's service file | `scripts/40-app.sh` |
| `~/.local/state/pet/state.json` | the brain | the screen, only |
| `~/.local/state/pet/commands.log` | every command's name | the shell hook, only |
| `~/.local/state/pet/backups/` | brains saved by `update.sh` and `reset-pet.sh` | the scripts |
| `~/.pet/` | the rescue puzzle, only while fainted | the screen |
| `/run/pipet/events.sock` | the doorbell for button presses and `pet` requests | the screen |
| `~/.config/mpd/` | MPD's settings and database | `scripts/30-music.sh`, MPD |
| `~/Music/` | your songs | you |
| `~/.ssh/pi-pet-deploy` | the read-only key the Pi uses to download updates from GitHub | `scripts/link-github.sh` |

## 3. The programs that run

| Service | Runs as | Does | Listens on | Check it |
|---|---|---|---|---|
| `pet-screen` | root (needs the screen's SPI pins, and reboot/shutdown) | the pet, the screen, the menu | `/run/pipet/events.sock` | `systemctl status pet-screen` |
| `mpd` | you (user service) | plays music | port 6600 | `systemctl --user status mpd` |
| `pisugar-server` | root | talks to the battery chip, runs the button's commands | 8421 (web page), 8423 (commands) | `systemctl status pisugar-server` |
| `sshd` | root | lets you log in from a laptop | port 22 | `systemctl status ssh` |

Logs: `journalctl -u pet-screen -n 50` (system services), `journalctl --user -u mpd`
(yours).

## 4. A command's journey

What happens when you type `ls | wc -l` and press Enter:

1. **bash** runs it. Before showing the next prompt, it runs `PROMPT_COMMAND`, which
   includes `__pet_hook` (`config/shell/pet-hook.bash`).
2. **The hook** reads the last history line, blanks out anything in quotes, splits it
   at `|`, `&&`, `||` and `;`, and keeps only the command **names**. It writes one line
   to `commands.log`: `1796508191<TAB>0<TAB>p<TAB>ls wc`. That's the time, the exit code,
   the flags (`p` pipe, `r` redirect, `s` sudo) and the names. A command starting with a
   space isn't in history, so it isn't logged.
3. **The screen** notices the file grew (it checks every couple of seconds).
   `CommandLog.read_new` (`pet/sources.py`) reads the new lines from where it stopped
   last time.
4. **`PetEngine.poll`** (`pet/engine.py`) gives each one to **`model.apply_command`**
   (`pet/model.py`). That function:
   - drops it if the pet is still an egg and the Pi isn't on Wi-Fi yet;
   - shows the confused face for exit code 127 (command not found), and gives nothing;
   - for every new name: a feast, a "Yum!", and the name goes into `known`;
   - gives the bonus for pipes and redirects, and holds food to 50 an hour;
   - checks the badges (`pet/achievements.py`) and the level.
5. **The engine** checks the missions (`pet/missions.py`). If one just got done, it says
   so. If several things happened at once (new + badge + level + mission), it merges
   them into one bubble, most important first (`mood.merged`).
6. **The engine saves** `state.json` (atomically: write a new file, then swap it in).
7. **`mood.current`** picks the face and words, and **`render.pet_home`** draws them.
   The e-ink refreshes (never more than every 3 seconds).

Try it: type `pet`, then one command from `pet tips`, then `pet` again. XP went up by 10,
and the screen says *Yum!*

`pet name Mochi` and `pet revive CODE` take another route. The `pet` command sends
`cmd:name Mochi` to the socket. The screen's engine handles it (`PetEngine.request`),
writes the answer into `state.json`, and `pet` reads it back and prints it. So only one
program ever writes the brain.

## 5. The pet's rules

All the numbers below come from `pipet/pet/rules.toml`. Change them there (Mission 10).

### Food, fun and XP

| Something happens | Food | Fun | XP |
|---|---|---|---|
| A command it has **never** tasted | +10 | +5 | +10 |
| A command it knows (not repeated within 10 minutes) | +1 | | |
| A pipe or a redirect | +3 | | |
| A program running a while (htop, a script...) | | +2 | |
| A badge | | | +25 |
| The first command of a day | | | +5 |
| Music, per hour (up to 60) | | +6 | |
| Only music for 2 hours, no commands (per hour) | | −5 | |
| Time passing, per hour | −2 (−1 at night) | −1.5 | |

Food can rise at most **50 per hour**, so spamming `ls` doesn't work. Variety does.
A typo (exit code 127) gives nothing.

### Levels and cravings

| Level | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| XP needed | 0 | 40 | 100 | 180 | 280 | 400 | 550 | 750 | 1000 | 1300 | 1700 | 2200 |

Every two levels unlock the next group ("tier") of `curriculum.toml`. The pet craves
untasted commands from the unlocked tiers, except the ones a later mission teaches: those
wait until that mission is the current one (`missions.saved_for_later`), so a craving
never ticks off a mission she hasn't read.

| Levels | Tier | Commands |
|---|---|---|
| 1–2 | Explore | `pwd` `ls` `cd` `cat` `echo` `clear` `whoami` `date` `man` `history` `less` `uname` |
| 3–4 | Files | `mkdir` `touch` `nano` `cp` `mv` `rm` `head` `tail` `wc` `file` `tree` `du` |
| 5–6 | Search & pipes | `grep` `find` `sort` `uniq` `which` `df` `diff` `cut` `tr` `xargs` |
| 7–8 | System | `htop` `ps` `free` `uptime` `kill` `sudo` `apt` `systemctl` `journalctl` `vcgencmd` `lsblk` `pinout` |
| 9+ | Network & scripts | `ip` `ping` `curl` `hostname` `ssh` `scp` `mpc` `chmod` `crontab` `python3` `git` |

### What the screen shows (the first that applies wins)

| Order | Mood | When |
|---|---|---|
| 1 | egg | not hatched yet. It shows the way in: plug in the cable → `ssh` line → "give me Wi-Fi" |
| 2 | fainted | food at 0 for 24 hours. Shows the puzzle hint |
| 3 | reaction | something just happened, for 2 minutes: new command, level, badge, typo, mission done, hatched, an answer to `pet name` |
| 4 | unwell | the Pi: hotter than 70°C, power too weak, SD card over 90% full, memory under 10%, battery under 15% |
| 5 | sleeping | at night (23:00–07:00), after 10 minutes of nothing. Never while music plays. (`[sleep] idle_minutes` can add daytime naps; 0 = none) |
| 6 | hungry | food under 20: "feed me a command! Maybe `pwd`?" |
| 7 | bored | only music for 2 hours |
| 8 | busy | load over 2.0 |
| 9 | calm | otherwise: happy (food above 60 and fun above 40) or neutral. The words change every 5 minutes, through the next 3 cravings and "I know N commands" |

### Badges (`pipet/pet/achievements.py`)

| Badge | Earned by |
|---|---|
| First command! | any command (the one that hatches it) |
| First pipe \| | a line with `\|` |
| First redirect > | a line with `>` |
| Used sudo | a line with `sudo` |
| Read the manual | `man` |
| Edited a file with nano | `nano` |
| Ran your own script | `./anything` |
| 10 / 25 / 50 commands learned | knowing that many different commands |
| 7 days in a row | using the terminal 7 days running |
| Rescued your pet | `pet revive` with the right code |

### Egg, fainting and rescue

- **Egg.** A brand-new pet (`PetState.newborn`) is an egg. It doesn't get hungry. Its
  first command **on Wi-Fi** hatches it, with fresh stats. On the cable only, commands are
  ignored, so it can't hatch somewhere you could lose access to it.
- **Fainting.** If food sits at 0 for 24 hours, the pet faints and can't eat. The screen
  hides a code in `~/.pet`. The puzzle gets harder with the level: a hidden file, a maze
  of folders, a long diary to `grep`, a forest to `find` in, a wall of words to count.
  `pet revive CODE` brings it back with at least food 40 and fun 50, and earns *Rescued your pet*.

## 6. The brain: `state.json`

| Field | Holds |
|---|---|
| `name`, `born`, `hatched` | who it is, when it hatched (Unix time), egg or not |
| `stats` | `{"food": 63.2, "fun": 51.0}`: one entry per `[stats.X]` in rules.toml |
| `xp` | experience points (the level is worked out from them) |
| `known` | every command it has tasted: `{"ls": {"first": time, "count": 42}}` |
| `achievements` | badge id → when it was earned |
| `recent` | when each command was last used (for the 10-minute repeat rule) |
| `active_days` | the last 30 days you used the terminal (for streaks) |
| `gain_hour`, `gained_this_hour` | the 30-food-per-hour counter |
| `last_command_at`, `last_activity_at`, `last_tick`, `music_since` | clocks for sleeping, boredom and time passing |
| `starving_since`, `fainted`, `rescue` | fainting, and the puzzle's answer |
| `last_event` | the reaction on screen right now |
| `log_offset`, `log_inode` | how far into `commands.log` it has read |

Old or hand-edited brains are upgraded and checked when loaded (`PetState.from_dict`).
A broken one is kept as `state.broken-*.json`, and a new egg starts:
[06 Recovery](06-recovery.md) shows how to bring the old one back.

## 7. Code architecture

### Layers

```
 adapters (talk to the outside):  cli.py · events.py · pisugar.py · config.py
                                  ui/display.py · ui/player.py · ui/system.py
                                              │
 the device (the screen program): ui/app.py ── ui/menu_tree.py ── ui/render.py
                                              │
 the seam:                              pet/engine.py   (the only writer of state.json)
                                              │
 the pet (pure logic, no hardware):    pet/model.py · mood.py · missions.py
                                       achievements.py · rescue.py · state.py
                                       rules.py + rules.toml · curriculum.toml
                                       missions.toml · faces.py
```

Each adapter with hardware behind it has a fake twin: `DemoPlayer`, `DemoSystem` and
`PreviewDisplay`. The previews and tests use those, so everything except the real
hardware runs on a laptop.

### Where to change what

| You want to... | Change | Then |
|---|---|---|
| change a game number | `pipet/pet/rules.toml` | `sudo systemctl restart pet-screen` |
| add a stat (like energy) | a new `[stats.X]` + a line in a `[gains.X]` | restart |
| add a craving | a line in `pipet/pet/curriculum.toml` | restart |
| change what proves a mission | `pipet/pet/missions.toml` | restart |
| add a badge | one line in `pipet/pet/achievements.py` | restart |
| change or add a face | `pipet/pet/faces.py` | `pet preview`, then restart |
| change the words | `REACTIONS` and the mood functions in `pipet/pet/mood.py` | restart |
| add a mood | a function in `mood.py`, added to `MOODS` | restart |
| change how a screen looks | `pipet/ui/render.py` | `pet preview`, then restart |
| add a menu item | `pipet/ui/menu_tree.py` | restart |
| change a path or a port | `pipet/config.py` | restart |

After any change: `pet preview ~/preview` to see every screen, and the tests (section 9).
A typo in a TOML file stops the screen with a message naming the line:
`journalctl -u pet-screen -n 20`.

## 8. The lessons

### How they're organised

Fifteen missions in four stages. Each topic is **taught in one mission only**: later
missions use it, and say where it came from. The order follows the open courses listed
in each mission's *Go further* line (Software Carpentry, MIT's Missing Semester, Linux
Journey, *The Linux Command Line*).

| # | Mission | Teaches | Needs | Proof (`missions.toml`) |
|---|---|---|---|---|
| | **1 · The basics** | | | |
| 01 | Say hi | terminal, prompt, options and arguments, `--help`, Tab and ↑, exit codes | hatch day | named, `whoami`, `uname` |
| 02 | Feed it | the file tree, paths, `man`; `nano`, `cp`, `mv`, `rm`, wildcards | 01 | `pwd` `ls` `cd` `cat` `man` `cp` `mv` |
| 03 | Find its brain | hidden files, `file`, `head`, `tail -f`, `less`, JSON, Unix time | 02 | `tail` `head` |
| 04 | Pipes | `\|`, `>`, `>>`, stderr, `/dev/null`, filters, `find`, `grep -r` | 03 | pipe and redirect badges, `grep` `uniq` `find` |
| | **2 · Power user** | | | |
| 05 | Install new programs | users and groups, `sudo`, root, `apt` | 04 | sudo badge, `apt` `id` |
| 06 | Your first script | scripts, permissions and owners, `chmod`, variables, loops, `if`, PATH | 02, 05 | `chmod`, own-script badge |
| 07 | DJ from the terminal | MPD, `mpc`, playlists, clients and servers, ports | 02 | `mpc` |
| 08 | Pi doctor | processes, `htop`, jobs, signals, `kill`, `df`/`du` | 04 | `htop` `kill` `free` |
| 09 | Services | the boot, systemd, system and user services, the journal, timers, cron | 06, 07, 08 | `systemctl` `journalctl` |
| | **3 · Make it yours** | | | |
| 10 | Change the rules | config files, TOML, backups and `diff`, `.bashrc`, `alias`, the prompt | 02, 09 | `alias` `source` |
| 11 | Draw a face | Python, tests, reading a traceback | 10 | `python3` |
| 12 | Git | git on your own: commits, history, time travel, `.gitignore` | 06 | `git` |
| 13 | Teamwork on GitHub | `gh`, remotes, push and pull, branches, pull requests, issues | 11, 12 | `gh` |
| | **4 · Networks** | | | |
| 14 | Your network | IP, routes, DNS, `ping`, ports and `ss`, `curl`; SSH: fingerprints, keys, `scp` | 04, 07 | `ip` `ping` `ss` |
| 15 | A fixed address (advanced) | DHCP, MAC addresses, the router, reservations | 14 | none: optional |

### How progress works

`pet mission` asks `pipet/pet/missions.py`, which looks at what the pet already
remembers (`known` and `achievements` in the brain). It saves nothing of its own. A
mission is done when all its proof items are there, and the current mission is the
first one not done. So the missions can be done in any order, and resetting the pet
resets the progress too.

The rule that keeps the progress honest: **a proof must be something only its own
mission asks you to type.** If an earlier mission (or a doc she reads early, like
`docs/04-music.md`) also used it, the later mission would tick off before it's read.
When you change a mission, check its commands against `missions.toml`. The pet's
cravings follow the same rule by themselves: see section 5.

### Adding or changing a mission

1. Write or edit `missions/NN-name.md`. Keep the frame: **Goal**, **You'll need**,
   sections, **Challenges**, **You learned**, **Go further**.
2. Add or change its `[[mission]]` in `pipet/pet/missions.toml`: number, title, file and
   proof.
3. Add it to the tables in `missions/README.md`, `README.md` and section 8 here.
4. Run the tests: `tests/test_missions.py` checks that every mission file exists, has a
   *Goal* line, is listed, and that every badge in a proof is real.

## 9. Main commands

### Every day

| Command | Does |
|---|---|
| `pet` | how it's doing: face, stats, XP, the mission you're on, what it craves |
| `pet mission` | every mission ticked off, what's left in the current one, where to read it |
| `pet tips` | the next commands it wants to taste |
| `pet learned` / `pet badges` | every command it knows / every badge |
| `pet name NAME` | rename it (12 letters at most) |
| `pet revive CODE` | rescue it after it faints |
| `pet --help` | all of the above |

### The button (PiSugar)

| | Tap | Double tap | Hold |
|---|---|---|---|
| Pet screen | play / pause | next song | open the menu |
| Menu | move down | select | back |
| A message | back | back | back |

Menu: Now playing · Library · Playlists · Previous track · Playback (shuffle, repeat,
volume, sleep timer) · Pet (stats, learned commands, what to try next, achievements) ·
System (Pi health, battery, IP address, network, rescan music, reboot) · Shut down.

### Looking after it

| Command | Does |
|---|---|
| `systemctl status pet-screen` | is the screen program running? |
| `sudo systemctl restart pet-screen` | restart it after changing code or settings |
| `journalctl -u pet-screen -n 50` | what it said lately: errors show up here |
| `journalctl -u pet-screen -f` | follow it live (Ctrl+C to stop) |
| `systemctl --user status mpd` / `restart mpd` | the music server |
| `tail -f ~/.local/state/pet/commands.log` | watch the pet hear you |
| `less ~/.local/state/pet/state.json` | read the brain (don't edit it) |
| `pet preview ~/preview` | draw every screen as a PNG, without touching the real one |

### The scripts (`~/pi-pet/scripts`, run as yourself unless it says sudo)

| Script | Does |
|---|---|
| `update.sh` | downloads the newest version from GitHub and installs it safely. It refuses if you have uncommitted changes or you're on a branch. It tests the new code on pictures first, backs up the brain, restarts, and puts everything back if anything fails |
| `reset-pet.sh` | a new egg. The old brain goes to `backups/`. `--list` and `--restore FILE` bring an old pet back. (`--gift` is for the person who gives the Pi away: it also removes Wi-Fi and powers off) |
| `faint-test.sh` | makes the pet faint now, to test the rescue puzzle. Prints the line that undoes it |
| `link-github.sh` | connects `~/pi-pet` to GitHub with a read-only key, so `update.sh` works |
| `sudo ./scripts/provision.sh` | sets up a fresh Pi: packages, battery, music, the app, the hook (steps 10–50, each safe to run again) |

### Tests

```bash
cd ~/pi-pet
/opt/pi-pet/venv/bin/python -m unittest discover -s tests -t .     # everything
python3 -m unittest tests.test_pet                                  # just one file
```

| File | Checks |
|---|---|
| `test_pet.py` | the brain: rules, moods, the shell hook, the log reader, vitals, the rescue puzzle, the egg |
| `test_missions.py` | missions: which one you're on, the celebration, merged bubbles fit the screen |
| `test_usability.py` | every screen and every button, walked like a person with one button would; every text fits |
| `test_extending.py` | changing the pet without changing code (new stats, cravings, faces), and old bugs |
| `test_robustness.py` | things that must never break it: a broken brain, a made-up log line, a garbled button message, shutting down with MPD broken |
| `test_music.py` | MP3 tags → MPD → the screen (needs MPD: skipped without it) |
| `test_battery.py` | battery chip → pisugar-server → the screen |
| `test_end_to_end.py` | the whole screen program running for real, with fakes for the hardware |

### Git, in one breath

`git status` (what's going on) · `git diff` (what changed) · `git add` + `git commit -m`
(save a snapshot) · `git log --oneline` (history) · `git restore FILE` (undo) ·
`git switch -c feature/x` (a branch) · `git push` / `git pull` (to and from GitHub) ·
`gh pr create` (ask for a review). Missions [12](../missions/12-git.md) and
[13](../missions/13-teamwork.md) explain them all.

## 10. Words

| Word | Means |
|---|---|
| **shell** | the program that reads what you type (bash) |
| **process** | a running program. **PID**: its number |
| **daemon / service** | a program that runs in the background, started by systemd |
| **systemd** | the first program Linux starts (PID 1). It starts and watches every service |
| **unit file** | a service's settings file for systemd |
| **socket** | a door programs talk through: a file (`events.sock`) or a network port (6600) |
| **port** | a numbered door on an IP address (22 SSH, 6600 MPD, 8421/8423 battery) |
| **root** | the administrator user, number 0. **sudo** runs one command as root |
| **exit code** | the number a command ends with: 0 OK, 127 not found, 130 Ctrl+C |
| **stdout / stderr** | a program's normal output / its error output |
| **TOML / JSON** | text formats for settings (TOML) and data (JSON) |
| **editable install** | the pet's Python runs straight from `~/pi-pet`, so edits count after a restart |
| **e-ink** | a screen that keeps its picture with no power, but redraws slowly |
| **SPI / I²C** | the two kinds of wire the screen (SPI) and the battery chip (I²C) use to talk to the Pi |
| **deploy key** | an SSH key that belongs to one GitHub repository, not to a person |
