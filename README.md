# pi-pet

A tiny Linux computer with a pet living on its e-ink screen.

![The pet on the home screen](docs/img/01-pet-happy.png)

**The pet eats terminal commands.** Every command you type in a terminal (on the
Pi's desktop or over SSH) feeds it. A command it has never tasted before is a
feast, and it levels up. It asks for new commands to try, so it always has
something new to teach you. It gets bored if you only play music for hours,
it gets hot when the Pi gets hot, and if you forget about it for a couple of
days it **faints**. You wake it up by solving a little terminal puzzle.

It's also a **music player** (the button plays, pauses and skips), and it shows
how the Raspberry Pi is doing: temperature, CPU, processes, battery.

| | |
|---|---|
| ![](docs/img/02-pet-new-command.png) | ![](docs/img/07-pet-bored.png) |
| ![](docs/img/06-pet-hot.png) | ![](docs/img/09-pet-fainted.png) |

## Start here

0. [Your journey](docs/your-journey.md): how to learn this, and what you can build
1. [00 Hardware](docs/00-hardware.md): what's in the box
2. [01 Assembly](docs/01-assembly.md): put it together
3. [Hatch day](docs/hatch-day.md): plug in the cable, connect from a laptop, hatch the egg
   ([02 First boot](docs/02-first-boot.md) for every time after)
4. [Mission 1](missions/01-say-hi.md): say hi and give your pet a name

Then keep reading the docs and doing missions in any order you like.

| Docs | |
|---|---|
| [03 Meet your pet](docs/03-meet-your-pet.md) | How it eats, moods, levels, fainting |
| [04 Music](docs/04-music.md) | Adding songs, the button, music from the terminal |
| [05 Getting in](docs/05-getting-in.md) | The desktop, SSH from a laptop, the cable |
| [06 Recovery](docs/06-recovery.md) | When something doesn't work |
| [07 How it works](docs/07-how-it-works.md) | The code, the services, how the pet hears you |
| [Handbook](docs/handbook.md) | The reference: every program, file, rule, lesson and command, in one place |

| Missions | You learn |
|---|---|
| [01 Say hi](missions/01-say-hi.md) | The terminal, `pet`, options and arguments, `--help`, keyboard superpowers, exit codes |
| [02 Feed it](missions/02-feed-it.md) | The file tree, paths: `pwd`, `ls`, `cd`, `cat`, `man`; your own files: `nano`, `cp`, `mv`, `rm`, wildcards `*` |
| [03 Find its brain](missions/03-find-its-brain.md) | Hidden files, `file`, `head`, `tail -f`, `less`, JSON, Unix time |
| [04 Pipes](missions/04-pipes.md) | `\|`, `>`, `>>`, stderr and `/dev/null`, `grep`, `sort`, `uniq`, `wc`, `find`, `grep -r` |
| [05 Install new programs](missions/05-install-programs.md) | Users and groups, `id`, `sudo` and root, `apt`, being careful |
| [06 Your first script](missions/06-first-script.md) | Scripts, permissions and owners, `chmod`, variables, loops, `if`, PATH |
| [07 DJ from the terminal](missions/07-dj.md) | `mpc`, playlists, clients and servers, ports |
| [08 Pi doctor](missions/08-pi-doctor.md) | Processes, `htop`, `kill`, signals, Ctrl+Z / `fg`, temperature, `df` / `du` |
| [09 Services](missions/09-services.md) | The boot, systemd, system and user services, `systemctl`, `journalctl`, your own timer, cron |
| [10 Change the rules](missions/10-change-the-rules.md) | Config files, TOML, backups and `diff`, `~/.bashrc`, `alias`, `source`, your prompt |
| [11 Draw a face](missions/11-draw-a-face.md) | Python, your first code change, tests, reading a traceback |
| [12 Git](missions/12-git.md) | Git on your own: commits, `diff`, `log`, time travel, `.gitignore` |
| [13 Teamwork on GitHub](missions/13-teamwork.md) | GitHub: push and pull, branches, pull requests, issues, reviews and comments |
| [14 Your network](missions/14-your-network.md) | IP addresses, `ping`, `ip`, `ss`, DNS; SSH explained: fingerprints, keys, `scp` |
| [15 A fixed address](missions/15-a-fixed-address.md) | DHCP, MAC addresses, your router (advanced) |

## Privacy: what the pet sees

The pet only learns the **names** of the commands you run (`ls`, `grep`...),
never the whole line, so file names, messages and passwords stay private.
Start a command with a space and it isn't recorded at all. Everything stays on
the Pi in `~/.local/state/pet/`. You can read it, and delete it. See
[07 How it works](docs/07-how-it-works.md#how-the-pet-hears-you).

## For the person setting it up

Fresh Raspberry Pi OS (64-bit, with desktop), then:

```bash
git clone https://github.com/GTolino/learn-linux-pi-pet.git ~/pi-pet && cd ~/pi-pet
cp provision.env.example provision.env && nano provision.env
sudo ./scripts/provision.sh
sudo reboot
```

Everything else, including the bench-test checklist: [builder notes](docs/builder-notes.md).
How it all fits together (hardware, services, boundaries, growing past the pet):
[architecture](docs/architecture.md).

## License

The code is MIT, and the missions and docs are CC BY 4.0: use them, change them, share
them, with credit. Details: [LICENSE](LICENSE).

## Thanks

- The faces are inspired by [Pwnagotchi](https://github.com/evilsocket/pwnagotchi).
  No code is copied: pi-pet is its own thing, pointed at learning Linux.
- [Waveshare](https://github.com/waveshareteam/e-Paper) for the display driver
  (downloaded during setup).
- [PiSugar](https://github.com/PiSugar/pisugar-power-manager-rs) for the battery service.
- [MPD](https://www.musicpd.org/), the music server.
