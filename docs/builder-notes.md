# Builder notes

For whoever prepares the SD card. Everything is scripted. The **VERIFY** items
couldn't be tested without the real hardware, so check them on the bench before
wrapping it up.

## On a laptop first

```bash
python3 -m venv .venv && .venv/bin/pip install pillow python-mpd2
.venv/bin/python -m unittest discover -s tests -t .    # 114 tests
.venv/bin/python -m tests.test_usability               # prints every screen → button → result
.venv/bin/python -m pipet preview preview/              # every screen as PNG
```

The tests cover:
- the pet's rules, with a fake clock (the egg and hatching, eating, the anti-spam cap, boredom, fainting, reviving, levels, achievements)
- the shell hook, in a real `bash -i`
- the command-log reader and the `/proc`/`/sys` vitals parsing
- that every face character exists in DejaVu Sans Mono
- that every rescue puzzle is solvable with the hinted commands
- every menu screen and button
- an end-to-end run with fake MPD and fake pisugar-server: buttons, a command
  arriving in the log, and `pet name` through the socket.

For pixel-exact previews, point `PET_FONT_DIR` at a folder with the DejaVu `.ttf`
files (the Pi uses DejaVu; a Mac falls back to Arial).

## Making the SD card

1. **Raspberry Pi Imager** → Raspberry Pi 3 → **Raspberry Pi OS (64-bit)** (with desktop).
   In *OS customisation*:
   - hostname `pi-pet`
   - **her username** with a temporary password
   - your home Wi-Fi
   - timezone and keyboard
   - *Services*: enable SSH with password.
2. Boot it, wait a couple of minutes, then:
   ```bash
   ssh herusername@pi-pet.local
   sudo apt update && sudo apt full-upgrade -y
   git clone https://github.com/GTolino/learn-linux-pi-pet.git ~/pi-pet
   cd ~/pi-pet
   cp provision.env.example provision.env && nano provision.env    # PET_USER=herusername
   sudo ./scripts/provision.sh
   sudo reboot
   ```
   Clone into **her** home as her user, so she owns the repo and can commit.
   (Or copy the folder from your laptop instead, keeping the hidden `.git` folder:
   `rsync -av --exclude .DS_Store --exclude __pycache__ pi-pet/ herusername@pi-pet.local:~/pi-pet/`)
   Each step can be re-run alone, e.g. `sudo ./scripts/provision.sh 30`.

| Step | Does |
|---|---|
| `10-base` | apt packages, SPI + I²C on, her user in `spi i2c gpio audio` |
| `20-pisugar` | pisugar-server (non-interactive, PiSugar 2 Pro) |
| `30-music` | disables system MPD, enables **her** MPD user service (linger), `~/.config/mpd/mpd.conf` with PipeWire output |
| `40-app` | venv in `/opt/pi-pet`, Waveshare driver download, `/usr/local/bin/pet`, `/etc/default/pi-pet`, `pet-screen.service`, PiSugar button → `pet button` |
| `50-shell-hook` | `/etc/pi-pet/pet-hook.bash`, loaded from `/etc/bash.bashrc` and `~/.bashrc` |

## Bench checklist

**Screen**
- [ ] After the reboot the pet is on the e-ink. If not: `journalctl -u pet-screen -n 50`.
- [ ] **VERIFY** orientation. Upside down → `PET_ROTATE_180=1` in `/etc/default/pi-pet`, restart.
- [ ] **VERIFY** the Waveshare driver works with Bookworm's gpiozero/lgpio (the driver is
      fetched from Waveshare's master branch; no flicker or `BUSY` timeouts in the journal).

**The hook**
- [ ] **VERIFY** in **LXTerminal** on the desktop: open a new terminal, `echo $PROMPT_COMMAND`
      contains `__pet_hook`, `ls` appears in `tail ~/.local/state/pet/commands.log`, and the
      pet reacts within ~5 s. (VTE's `vte.sh` can replace `PROMPT_COMMAND`; that's why the hook
      is also loaded at the end of `~/.bashrc`.)
- [ ] **VERIFY** over SSH: same thing.
- [ ] `notacommand` → confused face. A command with a leading space → not in the log.

**Battery and button**
- [ ] Battery % top right matches `echo "get battery" | nc -q 1 127.0.0.1 8423`.
- [ ] **VERIFY** the charging flag: plug/unplug USB-C, the ⚡ follows within a minute.
      (`battery_power_plugged` is new-model only; the code falls back to `battery_charging`.)
- [ ] `pet pisugar-setup` output showed `done` for all gestures and `safe_shutdown_level = 5`.
      If not, set them in the web UI `http://pi-pet.local:8421`:
      `/usr/local/bin/pet button single|double|long`.
- [ ] **VERIFY** the gestures: tap = play/pause, double = next, hold = menu.
      Check that **long press** isn't reserved by the PiSugar hardware for power-off.
      If it is, remap in `pipet/ui/app.py` (`press()`).

**Music**
- [ ] Copy a few MP3s to `~/Music`, **System › Rescan**, **Library › Shuffle everything**.
- [ ] **VERIFY** sound on the 3.5 mm jack with MPD as a *user service* through PipeWire,
      (a) logged in on the desktop, (b) headless after a reboot with nobody logged in
      (linger). `30-music` chose the output from `mpd --version`; see it in
      `~/.config/mpd/mpd.conf`. If PipeWire won't play headless, set
      `type "alsa"` + `device "default"` there and `systemctl --user restart mpd`.
- [ ] **VERIFY** the default PipeWire sink is the headphone jack, not HDMI (`wpctl status`).
- [ ] The song name shows on the pet's music strip.

**Health and pet**
- [ ] **VERIFY** `vcgencmd get_throttled` works as root (the screen runs as root). With a weak
      power supply the pet should look sick.
- [ ] Run `yes > /dev/null` in two terminals for a few minutes: CPU %, temperature and the
      "busy" face respond. `pkill yes` after.
- [ ] Start `htop` and leave it a couple of minutes: fun goes up (new long-running program).
- [ ] Faint test without waiting a day: `./scripts/faint-test.sh` (backs the pet up, sets food
      to 0 and `"starving_since": 1`, restarts the screen).
      The rescue hint appears within a minute and `~/.pet` exists. Solve it and `pet revive`.
      Undo it with the `reset-pet.sh --restore` line the script prints.

**Getting in**
- [ ] **System › IP address** shows the Pi's IP and an `ssh` line that works from a laptop.

**Power**
- [ ] **Shut down** from the menu: *Goodbye* stays on the e-ink after power-off.
- [ ] **VERIFY** battery life with the desktop running vs. headless (note it in 00-hardware).

## The shared GitHub repo

The code lives at `github.com/GTolino/learn-linux-pi-pet` (public: she can read the
missions there from hatch day on). Missions
[12](../missions/12-git.md) and [13](../missions/13-teamwork.md) teach her to work on
it with you through pull requests. Before she gets there:

- [ ] `main` is pushed to the repo.
- [ ] She has a GitHub account, and you've invited it: repo **Settings → Collaborators
      → Add people**. She accepts the invitation from the email or her notifications.
- [ ] Optional: in **Settings → General → Pull Requests**, leave only **Allow merge
      commits** on, so `git branch -d` works after a merge, as Mission 13 says.
      (Squash merges make it refuse.)

"Never commit straight to `main`" is a team rule. Now that the repo is public, GitHub can
also enforce it: **Settings → Rules → Rulesets**, target `main`, *Require a pull request*. The templates in `.github/` give every pull request
and issue the questions to answer (what, why, how it was tested).

## Updating it later, and starting over

On the Pi, as her user (not with `sudo`):

| | |
|---|---|
| `./scripts/update.sh` | `git pull` of `main` + restart, safely: refuses if there are uncommitted changes or she's on a branch; fast-forward only; renders every screen with the new code before touching the real one; backs up `state.json` (keeps the last 10 in `~/.local/state/pet/backups/`); installs a changed service file or shell hook; restarts and watches for 15 s. If the preview or the restart fails, it resets to the old commit and restores the brain. |
| `./scripts/link-github.sh` | Connects `~/pi-pet` to GitHub with a read-only deploy key, so `update.sh` works before she has an account. Run, add the printed key on GitHub, run again. (A public repo could also be read over `https://` without a key; the key keeps working either way.) |
| `./scripts/faint-test.sh` | Makes the pet faint now, to test the rescue puzzle. Backs it up first and prints the line that undoes it. Refuses an egg (it can't starve). |
| `./scripts/reset-pet.sh` | A new pet. Stops the screen (the only writer), moves `state.json` to `backups/`, removes the rescue puzzle, starts the screen. `--list` / `--restore FILE` bring an old pet back. **`--gift`** is for you only, the last thing before wrapping: see below. |

The pet's data never lives in the repo, so `git pull` can't touch it. A new pet starts
reading `commands.log` at its end, so it doesn't eat the old pet's history.

**Linking the Pi to GitHub, before she has an account:** `./scripts/link-github.sh` (as her,
no sudo). It makes a read-only **deploy key** on the Pi (`~/.ssh/pi-pet-deploy`): an SSH key
that belongs to the repository, not to anyone's account. The script prints it. Add it on
GitHub under *Settings → Deploy keys*, leaving *Allow write access* off. Then run the
script again. It checks GitHub's fingerprint and points `origin` at
`git@github.com:GTolino/learn-linux-pi-pet.git` with that key (`core.sshCommand`). It also
fixes the Mac settings an `rsync` copy brings along, and makes `main` follow `origin/main`.
From then on, `./scripts/update.sh` works. `--gift` keeps the key.

**When she has her own account:** invite her (*Settings → Collaborators*). Mission 13,
step 2, switches her copy to her own `gh` login. Then you can delete the deploy key on
GitHub.

## Before wrapping it

Nobody knows her Wi-Fi, so on [hatch day](hatch-day.md) she connects with the Ethernet
cable first: a new pet is an **egg** that shows "plug my cable into your router", then the
`ssh` line to type. She adds her Wi-Fi with `sudo raspi-config`, and her first command
on Wi-Fi hatches it (not before: a pet she could only reach by cable would lock her out
once the cable is gone).

1. **Set the temporary password** for the card: `passwd`.
2. **VERIFY once** where Raspberry Pi Imager stored your Wi-Fi password:
   `nmcli -f NAME,TYPE,FILENAME connection show` and
   `sudo grep -rIl 'YOUR-WIFI-NAME' /etc /boot/firmware`. `--gift` deletes the
   NetworkManager connections; any other copy has to go too.
3. **Rehearse hatch day** exactly as she will:
   - Gift-wrap (next step). The Pi switches off with the egg on screen. **Don't plug
     it in or type anything until it's off** (green light stopped): a command typed
     before that hatches the egg.
   - Plug the cable into your router and switch the Pi on. The egg says *No network yet*,
     then shows the `ssh` line.
   - SSH in with that line and type `ls`: still an egg (it only hatches on Wi-Fi).
   - `sudo raspi-config` → *System Options* → *Wireless LAN* → your Wi-Fi. Within a
     minute the egg says *Wi-Fi works!*; the next command hatches it.
   - Unplug the cable. **System › IP address** shows the Wi-Fi line, and SSH works over Wi-Fi.
4. **Gift-wrap for real**, over Wi-Fi with the cable unplugged:
   ```bash
    history -c && ~/pi-pet/scripts/reset-pet.sh --gift
   ```
   (The leading space keeps that line out of the history.) It asks you to type GIFT,
   then deletes the pet, every backup, the command log, the shell history and every
   saved Wi-Fi network. Then it draws the egg and powers off. Your SSH connection
   drops: that's expected. The e-ink keeps showing the egg in the box.
5. **Print [`docs/print/hatch-day.pdf`](print/hatch-day.pdf)** (A4, both sides) and put it
   in the box. Write her username and the password in the boxes on the front by hand:
   they're never in the repo. The front is hatch day; the back is where it all goes.
   To change it, edit `docs/print/hatch-day.html` and export it again (the command is
   at the top of that file).

## Design notes

- **One owner per piece of hardware.** pisugar-server owns the battery chip; only
  `pet-screen` draws on the e-ink; only the engine writes `state.json` (`pet name`/`pet revive`
  go through the event socket).
- **The pet is pure logic with an injected clock** (`pipet/pet/model.py`), which is why
  days of pet life can be tested in milliseconds.
- **The screen runs as root** (SPI, reboot and poweroff without polkit questions). It reads and
  writes in her home and `chown`s what it creates there. The rescue puzzle only ever deletes a
  `~/.pet` that has its own marker file in it.
- **MPD as her user service**, because on the desktop image the sound card belongs to her
  PipeWire session.
- **Privacy**: the hook stores command names, never arguments.
