# Mission 09 · Services

**Goal:** understand the programs that run by themselves, and make your own.

**You'll need:** [Mission 06](06-first-script.md) (scripts), [Mission 07](07-dj.md) (MPD, a
server), [Mission 08](08-pi-doctor.md) (processes, signals).

When the Pi switches on, nobody types `pet screen` or starts the music. Something
starts them. That something is **systemd**: the very first program Linux runs
(its PID is 1). It starts every **service** (a program that should always be
running), restarts them if they crash, and stops them at shutdown.

## What happens when you switch it on

```
power on ─> firmware (the Pi's chip) ─> the Linux kernel ─> systemd (PID 1)
                                                               │
              ┌──────────────────┬─────────────────────┬───────┴──────────┐
         pisugar-server     pet-screen            networking        you log in
          (the battery)   (pet + e-ink)      (Wi-Fi, SSH server)         │
                                                                   your services:
                                                                  mpd (the music)
```

The **kernel** is the heart of Linux: it talks to the hardware and shares the processor
between processes. Everything else is started, directly or not, by systemd. See it:
`ps -p 1` (process number 1), and `systemd-analyze` says how long the last boot took.

## Look at the services

```bash
systemctl status pet-screen
```

`systemctl` is how you talk to systemd. `status` shows something like:

```
● pet-screen.service - pi-pet: the pet and music on the e-ink screen
     Loaded: loaded (/etc/systemd/system/pet-screen.service; enabled; ...)
     Active: active (running) since Sat 2026-12-05 14:03:11 GMT; 2h ago
   Main PID: 712 (pet)
     Memory: 30.2M
     ...
Dec 05 14:03:12 pi-pet pet[712]: ...the last lines it printed...
```

| Line | Means |
|---|---|
| `●` green | running fine. Red means it crashed |
| `Loaded: ... enabled` | where its settings file is, and `enabled` = it starts at boot |
| `Active: active (running)` | it's running now, and since when |
| `Main PID` | its process number ([Mission 08](08-pi-doctor.md)) |
| the last lines | the newest things it said in its log |

Press **q** to get your prompt back. Look at the others:

```bash
systemctl status pisugar-server   # the battery
systemctl --user status mpd       # the music. --user: it's one of *your* services
systemctl list-units --type=service --state=running   # every running service
```

**System services and your services.** `pet-screen` and `pisugar-server` are **system**
services: they belong to the whole Pi, run as root (or their own user), and need `sudo`
to change. MPD is a **user** service: systemd runs it as *you*, so it can read *your*
Music folder, and you control it without `sudo`, with `systemctl --user`. That's the
server from [Mission 07](07-dj.md): `systemctl --user restart mpd` restarts it, and the
music clients find it again on port 6600.

## Unit files

Each service has a **unit file**: a small text file that tells systemd how to run it.

```bash
systemctl cat pet-screen
```

The important lines: `ExecStart=` is the command it runs, `Restart=always` means
"if it crashes, start it again", and `WantedBy=multi-user.target` means "start it
at boot".

## Logs

Services don't have a window to print on. What they say goes into the **journal**,
a big log that systemd keeps. `journalctl` reads it:

```bash
journalctl -u pet-screen -n 20       # -u: only this service ("unit"). -n 20: the last 20 lines
journalctl -u pet-screen -f          # -f: follow, live (Ctrl+C to stop)
journalctl -b -p err                 # -b: since the last boot. -p err: only errors
```

When something doesn't work, the journal is the first place to look.

## Stop and start the pet

Changing system services needs `sudo` ([Mission 05](05-install-programs.md)):

```bash
sudo systemctl stop pet-screen       # what happens to the screen?
sudo systemctl start pet-screen
```

The e-ink keeps showing the last picture even when nothing is running: e-ink only
needs power to *change* the picture.

Try this: stop it again, then type a command the pet has never tasted (`pet tips` still
works, it only reads the brain). Nothing happens on the screen. Now start it: it reads
what it missed in the log, and says *Yum!* The log kept your command safe while the
pet was away.

| Command | Does |
|---|---|
| `start` / `stop` | start or stop it now |
| `restart` | stop then start (after you change its settings or code) |
| `enable` / `disable` | start it at every boot, or don't |
| `enable --now` | both: enable it **and** start it now |

## Big challenge: your own service

Make the Pi keep a diary by itself, every hour. It's three small files.

**1. A script**, like in [Mission 06](06-first-script.md):

```bash
mkdir -p ~/bin
nano ~/bin/diary.sh
```
```bash
#!/bin/bash
echo "$(date '+%F %H:%M') $(vcgencmd measure_temp)" >> ~/pi-diary.txt
```

`date '+%F %H:%M'` prints the date and time like `2026-12-05 14:03`. `>>` adds a
line at the end of the diary ([Mission 04](04-pipes.md)).

```bash
chmod +x ~/bin/diary.sh
~/bin/diary.sh && cat ~/pi-diary.txt     # test it by hand first: one line?
```

**2. A service** that runs the script. Your own services live in
`~/.config/systemd/user/`, because they run as you, like MPD:

```bash
mkdir -p ~/.config/systemd/user
nano ~/.config/systemd/user/diary.service
```
```ini
[Unit]
Description=Write the time and temperature in my diary

[Service]
Type=oneshot
ExecStart=%h/bin/diary.sh
```

- `Description=` is the name `systemctl status` shows.
- `Type=oneshot` means "it runs once and finishes", unlike the pet, which keeps running.
- `ExecStart=` is the command. `%h` means your home folder.

**3. A timer** that starts the service every hour:

```bash
nano ~/.config/systemd/user/diary.timer
```
```ini
[Unit]
Description=Every hour, write in my diary

[Timer]
OnCalendar=hourly
Persistent=true

[Install]
WantedBy=timers.target
```

- A timer starts the service with the same name: `diary.timer` starts `diary.service`.
- `OnCalendar=hourly` means at the start of every hour. Other options: `daily`,
  `*:0/15` (every 15 minutes), `Mon *-*-* 08:00` (Mondays at 8).
- `Persistent=true`: if the Pi was off when it should have run, it runs as soon as the
  Pi is back on.
- `WantedBy=timers.target` is what `enable` uses: "switch this on with the other timers at boot".

**Switch it on:**

```bash
systemctl --user daemon-reload           # systemd reads your new files
systemctl --user start diary.service     # run it once now: a new line in the diary?
systemctl --user enable --now diary.timer
systemctl --user list-timers             # NEXT shows when it runs next
```

No `sudo` anywhere: these are your services. Did something go wrong?
`systemctl --user status diary.service` shows its last messages.

Come back tomorrow: `cat ~/pi-diary.txt`. Was the Pi hotter in the afternoon?

**Timers or cron?** On older systems (and in lots of guides online), scheduled jobs are
written in a **crontab** instead: `crontab -e` opens yours, and a line like
`0 * * * * ~/bin/diary.sh` means "minute 0 of every hour". It still works on the Pi.
systemd timers take more files, but they log into the journal, can catch up if the Pi was
off (`Persistent=true`), and show up in `list-timers`. Good to recognise both.

**Small challenge:** the e-ink menu's sleep timer, from the terminal, without a service:
`sleep 1800 && mpc pause` (30 minutes, then pause). How is that different from a timer?
(Hint: close the terminal.)

**You learned:** the boot, the kernel, systemd, system and user services, `systemctl`,
unit files, the journal, `journalctl`, timers, cron, your own service.

**Go further:** [Linux Journey](https://linuxjourney.com), the lessons "Init" and
"Logging". For the details, the Arch Linux wiki on
[systemd](https://wiki.archlinux.org/title/Systemd) (written for Arch, but systemd works
the same on the Pi).
