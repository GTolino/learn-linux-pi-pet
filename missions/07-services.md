# Mission 07 · Services

**Goal:** understand the programs that run by themselves.

A **service** is a program that **systemd** (the first program Linux starts, PID 1)
starts at boot and keeps running.

```bash
systemctl status pet-screen       # the pet
systemctl status pisugar-server   # the battery
systemctl status pet-hotspot      # the Wi-Fi safety net (it runs once at startup, then stops)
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

**Challenge:** make your own service that writes the time to a file every minute.
Hints: `man systemd.timer`, put the files in `~/.config/systemd/user/`, then
`systemctl --user daemon-reload` and `systemctl --user enable --now yourname.timer`.

**You learned:** systemd, services, unit files, the journal, `sudo`.
