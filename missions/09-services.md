# Mission 09 · Services

**Goal:** understand the programs that run by themselves.

A **service** is a program that **systemd** (the first program Linux starts, PID 1)
starts at boot and keeps running.

```bash
systemctl status pet-screen       # the pet
systemctl status pisugar-server   # the battery
systemctl --user status mpd       # the music (yours!)
systemctl list-units --type=service --state=running
```

Each one has a **unit file** that says how to run it:

```bash
systemctl cat pet-screen
```

**Logs**: what services say goes into the **journal**:

```bash
journalctl -u pet-screen -n 20       # last 20 lines
journalctl -u pet-screen -f          # live (Ctrl+C to stop)
journalctl -b -p err                 # every error since boot
```

**Stop and start the pet** (needs `sudo`, the "do this as the administrator" command):

```bash
sudo systemctl stop pet-screen       # what happens to the screen? (e-ink keeps the picture!)
sudo systemctl start pet-screen
```

**Big challenge: your own service.** Make the Pi keep a diary by itself, every hour.
It's three small files. First a script, like in [Mission 06](06-first-script.md):

```bash
mkdir -p ~/bin
nano ~/bin/diary.sh
```
```bash
#!/bin/bash
echo "$(date '+%F %H:%M') $(vcgencmd measure_temp)" >> ~/pi-diary.txt
```
```bash
chmod +x ~/bin/diary.sh
~/bin/diary.sh && cat ~/pi-diary.txt     # test it by hand first
```

Then a **service** that runs it, and a **timer** that starts the service every hour.
They live in `~/.config/systemd/user/` because they run as you, like MPD:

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
(`%h` means your home folder.)

```bash
nano ~/.config/systemd/user/diary.timer
```
```ini
[Unit]
Description=Every hour, write in my diary

[Timer]
OnCalendar=hourly

[Install]
WantedBy=timers.target
```

Tell systemd about them and switch the timer on:

```bash
systemctl --user daemon-reload
systemctl --user start diary.service     # run it once now: a new line in the diary?
systemctl --user enable --now diary.timer
systemctl --user list-timers             # when will it run next?
```

Come back tomorrow: `cat ~/pi-diary.txt`. Was the Pi hotter in the afternoon?

**You learned:** systemd, services, unit files, the journal, `sudo`.
