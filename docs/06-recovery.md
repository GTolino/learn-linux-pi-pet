# 06 · Recovery

Things go wrong on every computer. Fixing them is how you learn most!
The first question is always: **which program** is not working, and **what does its log say**?

## The pet's screen doesn't change

```bash
systemctl status pet-screen          # running? "active (running)" is good
journalctl -u pet-screen -n 50       # its last 50 messages: errors are at the bottom
sudo systemctl restart pet-screen
```

E-ink keeps the last picture even when nothing is running, so a frozen screen
can mean the program stopped.

## The pet doesn't eat my commands

1. Open a **new** terminal (the hook only loads when a terminal starts).
2. Is the hook there? `echo $PROMPT_COMMAND` should mention `__pet_hook`.
3. Are commands being written down? Run `ls`, then:
   `tail -3 ~/.local/state/pet/commands.log`
4. Did you start the command with a space? Those are private on purpose.
5. Is the screen running? (above)
6. Is it still an egg? It only hatches once the Pi is on Wi-Fi ([Hatch day](hatch-day.md)).

## No sound

```bash
mpc                                  # is MPD playing? "[playing]"
systemctl --user status mpd          # is MPD running?
journalctl --user -u mpd -n 30       # its messages
wpctl status                         # which output is the default?
```

Most often the sound goes to HDMI instead of the headphone jack: pick the output
with the speaker icon on the desktop, or `wpctl set-default <number>`.

## The button does nothing

```bash
systemctl status pisugar-server      # the battery service runs the button commands
pet button single                    # pretend to tap it: does the music pause?
```

If `pet button single` works but the real button doesn't, open the PiSugar web page
`http://pi-pet.local:8421`. Under the button settings, *single/double/long tap*
should be turned on and run `/usr/local/bin/pet button single` (and `double`, `long`).

## Battery shows "--%"

```bash
systemctl status pisugar-server
echo "get battery" | nc -q 1 127.0.0.1 8423
```

## The screen is upside down

```bash
sudo nano /etc/default/pi-pet        # change PET_ROTATE_180=0 to 1
sudo systemctl restart pet-screen
```

## SSH stopped working

`ssh` hangs and then says *Connection timed out*, but the Pi is on (the pet's screen
changes). Most likely the router gave the Pi a **new address**. Hold the button →
**System › Network** for its Wi-Fi address now (or **System › IP address** for the
whole `ssh` line). To make the address stay the
same for good: [Mission 15](../missions/15-a-fixed-address.md).

## Get the newest version

When something new is merged on GitHub ([Mission 13](../missions/13-teamwork.md)):

```bash
cd ~/pi-pet
./scripts/update.sh
```

Run it as yourself, without `sudo` (it asks for your password when it needs it).
It refuses to run if git has changes you haven't committed, so nothing of yours is
ever overwritten. It backs up the pet's brain first, in `~/.local/state/pet/backups/`,
and if the new version crashes it puts the old one back by itself.

## Start over with a new pet

```bash
cd ~/pi-pet
./scripts/reset-pet.sh                  # asks first: type NEW
./scripts/reset-pet.sh --list           # every pet you can go back to
./scripts/reset-pet.sh --restore FILE   # bring one back
```

The old pet is never deleted: it's moved into `~/.local/state/pet/backups/`. The new
one starts as an egg: type any command to hatch it.

(Why not just delete `state.json`? The screen keeps the pet in memory and saves it
again a minute later. The script stops the screen first, then swaps the brain.)

## The pet forgot everything

If the screen program can't read the pet's brain (a typo after editing `state.json`
by hand, or the power went at a bad moment), it never throws it away. It renames it
and starts a new pet (an egg: any command hatches it):

```bash
ls ~/.local/state/pet/                  # state.broken-1733412000.json = the old brain
journalctl -u pet-screen | grep broken  # what was wrong with it
```

Fix the mistake in that file (`nano`, the error says which line), then put it back.
Use your file's real name (press Tab to complete it):

```bash
sudo systemctl stop pet-screen
cd ~/.local/state/pet
python3 -m json.tool state.broken-1733412000.json > /dev/null && mv state.broken-1733412000.json state.json
sudo systemctl start pet-screen
```

`python3 -m json.tool` checks the JSON first, and `&&` means `mv` only runs if it's valid.

## Start the pet over

Its whole life is in one folder. To start fresh (it forgets everything!):

```bash
sudo systemctl stop pet-screen
rm -r ~/.local/state/pet ~/.pet
sudo systemctl start pet-screen
```

## Everything is broken

Raspberry Pi OS can be reinstalled on the SD card, and then the setup scripts make
it a pi-pet again (it takes about half an hour). Your music and files would be gone,
so copy anything you care about first. The steps are in the [builder notes](builder-notes.md).
That's also a good reason to put your changes on GitHub ([Mission 12](../missions/12-git.md)).
