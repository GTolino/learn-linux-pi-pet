# Architecture

The whole device on one page: the hardware, the programs, how they talk, where
the boundaries are, and how to grow past the pet. For the friendlier tour, see
[07 How it works](07-how-it-works.md).

## The idea in one paragraph

A Raspberry Pi 3 with an e-ink screen and a battery. A **shell hook** writes the
*names* of the commands she types into a log. A **screen program** turns that log
into a virtual pet that wants new commands, shows the Pi's health, and doubles as
a one-button **music remote** for MPD. Everything the pet knows is in plain text
files she can read, and every moving part is a normal Linux service she can
inspect with `systemctl` and `journalctl`. The pet is the hook; Linux is the point.

## Hardware

```
          ┌──────────────────────────────┐
          │ Waveshare 2.13" e-Paper V4   │  250×122, black/white, SPI
          │ (HAT on the 40-pin header)   │
          └──────────────┬───────────────┘
                         │ SPI0: MOSI 10, SCLK 11, CE0 8 · DC 25, RST 17, BUSY 24
          ┌──────────────┴───────────────┐
 HDMI ────┤ Raspberry Pi 3 (B or B+)     ├──── 3.5 mm jack ── headphones
 USB  ────┤ 4× Cortex-A53, 1 GB RAM      ├──── Ethernet
          │ Wi-Fi + Bluetooth on board   │
          └──────────────┬───────────────┘
                         │ pogo pins: 5V, GND, I²C1 (SDA 2, SCL 3)
          ┌──────────────┴───────────────┐
          │ PiSugar 2 Pro (underneath)   │  5000 mAh, USB-C charging,
          │ battery chip 0x75, RTC 0x32  │  one button, real-time clock
          └──────────────────────────────┘
```

| Part | Bus | Owned by (the only program that talks to it) |
|---|---|---|
| e-ink panel | SPI + 3 GPIOs | `pet-screen` (Waveshare's Python driver, downloaded at setup) |
| PiSugar battery, button, RTC | I²C | `pisugar-server` (PiSugar's official daemon) |
| Sound | 3.5 mm / HDMI | her PipeWire session; MPD plays into it |
| Wi-Fi / Ethernet | on board | NetworkManager |

Notes:
- **Pi 3 Model B vs B+**: both work. The B's Wi-Fi only sees 2.4 GHz networks; the
  B+ also does 5 GHz. A 5 GHz-only network won't show up on a 3B.
- **Power**: the PiSugar feeds 5 V through the pogo pins. `pisugar-server` shuts the
  Pi down cleanly at 5 % (`safe_shutdown_level`, set by `pet pisugar-setup`).
  Under-voltage shows up as `vcgencmd get_throttled` bit 0, which the pet reports as "sick".
- **The button** is read by `pisugar-server` over I²C, not by GPIO. Gestures (tap,
  double, long) run a shell command; setup points all three at `pet button <gesture>`.
- **Free for her projects**: the PiSugar only uses 5 V, GND and I²C, and I²C is a shared
  bus, so her own I²C sensors can sit on it too (any address except `0x32` and `0x75`).
  The e-ink HAT covers the whole 40-pin header, so for GPIO electronics she'll need
  to wire the screen with jumper wires (only the pins above) or remove it.

## Software

### The programs

| Unit | Runs as | Job | Code |
|---|---|---|---|
| `pet-screen.service` | root | The pet, the e-ink screen, the button menu, the music remote | `pet screen` → `pipet/ui/app.py` |
| `pet-hotspot.service` | root | At boot: no known Wi-Fi within a minute → start the `pi-pet` hotspot, then exit | `pet wifi fallback` → `pipet/net.py` |
| `pisugar-server.service` | root | Battery %, charging, button gestures, safe shutdown | PiSugar's, not ours |
| `mpd.service` (user) | her | Plays `~/Music` into PipeWire; port 6600 for remotes | Debian's MPD, `~/.config/mpd/mpd.conf` |
| NetworkManager | root | Wi-Fi, Ethernet, hotspot | the OS's |
| the shell hook | her bash | Appends one line per command to `commands.log` | `/etc/pi-pet/pet-hook.bash` |

`pet-screen` runs as root because it drives SPI/GPIO, runs `nmcli` and powers off
without polkit prompts. It writes in her home, and `chown`s what it creates there.

### How they talk

Every connection is a plain-text contract she can watch with ordinary tools:

```
 her bash ──(PROMPT_COMMAND)──► ~/.local/state/pet/commands.log      "ts<TAB>exit<TAB>flags<TAB>names"
                                         │ read, offset remembered
                                         ▼
 pisugar button ─► pisugar-server ─► `pet button long` ─┐
 her terminal ───────────────────► `pet name Mochi` ────┼─► /run/pipet/events.sock ─► pet-screen
                                     (datagrams: "single", "double", "long", "cmd:<request>")
                                                                                       │
     ~/.local/state/pet/state.json ◄── only pet-screen writes it ◄────────────────────┤
     `pet`, `pet learned`... read it directly                                          │
                                                                                       ├─► e-ink (SPI)
     MPD :6600 ◄── commands + `idle` notifications ───────────────────────────────────┤
     pisugar-server :8423 ◄── "get battery" ───────────────────────────────────────────┤
     nmcli / ip / vcgencmd / /proc / /sys ◄── health and network, once a minute ──────┘
```

| Contract | Format | Writer → reader | Look at it |
|---|---|---|---|
| `commands.log` | TSV: time, exit code, flags `p`/`r`/`s`, command names | hook → engine | `tail -f ~/.local/state/pet/commands.log` |
| `state.json` | JSON of `PetState` (`pipet/pet/model.py`) | engine only → `pet` CLI | `cat ~/.local/state/pet/state.json` |
| `events.sock` | Unix datagram, one short text message | `pet button`/`pet name`/`pet revive` → screen | `pet button single` |
| PiSugar | text over TCP 8423 | screen ↔ pisugar-server | `echo "get battery" \| nc -q 1 127.0.0.1 8423` |
| MPD | MPD protocol over TCP 6600 | screen, `mpc`, phone apps ↔ MPD | `mpc` |
| `/etc/default/pi-pet` | `KEY=value` | setup → `pipet/config.py` | `cat /etc/default/pi-pet` |

### Inside `pipet/`

Arrows are imports. The pet logic depends on nothing but `config`; the
hardware sits behind small adapters that each have a fake twin for laptops and tests.

```
 cli.py  (the `pet` command; cmd_screen() is the composition root: it wires real parts)
   │
   ├── ui/app.py ─────── the event loop, buttons, menu tree, timers
   │     ├── ui/render.py   draws every screen (Pillow)      ── pure: image in, image out
   │     ├── ui/menu.py     one-button menu                  ── pure
   │     ├── ui/display.py  EpdDisplay   | PreviewDisplay (PNG files)
   │     ├── ui/player.py   MpdPlayer    | DemoPlayer
   │     ├── ui/system.py   RealSystem   | DemoSystem       (battery, health, Wi-Fi, power)
   │     └── pet/engine.py  ◄── the one seam between the device and the pet
   │
   ├── pet/  ── the pet, no hardware, no UI:
   │     model.py    rules: eat, tick, levels, faint, revive (clock passed in: testable)
   │     mood.py     face + speech from state and vitals
   │     faces.py    the faces          rules.toml / curriculum.toml   the numbers and cravings
   │     rescue.py   builds the faint puzzle in ~/.pet
   │     sources.py  commands.log reader, Pi vitals from /proc, /sys, vcgencmd
   │     engine.py   glue: owns state.json, the only writer
   │
   └── adapters:  events.py (socket) · pisugar.py (TCP 8423) · net.py (nmcli) · config.py (all paths and numbers)
```

### What's live and what's a copy

| You edit | Takes effect |
|---|---|
| Anything in `pipet/` (Python, `rules.toml`, `curriculum.toml`) | `sudo systemctl restart pet-screen` (it's an editable install: `/opt/pi-pet/venv` points at `~/pi-pet`) |
| `config/shell/pet-hook.bash` | `sudo ./scripts/provision.sh 50`, then a new terminal (installed as a copy in `/etc/pi-pet/`) |
| `config/systemd/*.service` | `sudo ./scripts/provision.sh 40` (copied to `/etc/systemd/system/`) |
| `config/mpd/mpd.conf` | only used once; afterwards edit `~/.config/mpd/mpd.conf` and `systemctl --user restart mpd` |
| `/etc/default/pi-pet` | `sudo systemctl restart pet-screen` (but `provision.sh 40` rewrites it from `provision.env`) |

## Audit: coupling and boundaries

**What holds up well**
- *One owner per resource.* One process per piece of hardware, one writer for
  `state.json`. Nothing fights over the SPI bus, the I²C chip or the pet's brain.
- *The pet is pure logic.* `pipet/pet/` never imports the UI or hardware code, and
  time is passed in, so days of pet life are tested in milliseconds.
- *Fakes at every hardware edge.* Display, MPD, battery, Wi-Fi and health all have a
  demo twin, which is why `pet preview` and the tests run on a laptop.
- *Crash-only service.* If the screen crashes, systemd restarts it in 10 s, and the
  traceback is in `journalctl -u pet-screen`. That's also how she learns to debug.

**Fixed in this audit**

| Problem | Effect | Fix |
|---|---|---|
| Hotspot safety net ran inside `pet-screen` | Stopping or replacing the pet silently removed the only way into a headless Pi away from home | Its own unit, `pet-hotspot.service` (`pet wifi fallback`) |
| Hook split on `\|`, `;`, `&&` inside quotes, and read heredoc text | `echo "x; hunter2"` logged `hunter2`, breaking the "names only" privacy promise | Quoted text is blanked and only the first line is read; tested in a real bash |
| An unreadable `state.json` was replaced by a new pet | A typo in a hand edit, or a power cut mid-write, erased the pet for good on the next save | The broken file is kept as `state.broken-<time>.json`; saves are `fsync`ed |
| A log line with a timestamp like `nan` or `1e20` | The screen crashed on every restart, forever (the read position isn't saved before the crash) | Such lines are skipped |
| `sudo pet wifi add` deleted the old network first | A too-short password left the Pi with no Wi-Fi | Password checked first; the new network is added before the old one is removed (by UUID) |
| Wi-Fi name on screen was the connection name | Showed `preconfigured` (Raspberry Pi Imager's name) instead of her network | Shows the SSID |
| Shutdown paused MPD first, unguarded | With MPD broken, **Shut down** just said "Oops" | Pausing is best-effort; same for the sleep timer |
| Garbled bytes on the button socket | Killed the listener thread: buttons dead until a restart | Decoded with replacement |

Each fix has a test in `tests/test_robustness.py` or `tests/test_pet.py` that fails on the old code.

**Coupling left on purpose** (worth knowing before changing them)
- `pet-screen` does three jobs: the pet, the music remote and the device menu
  (network, health, power). Retiring the pet means changing `ui/app.py` (below),
  not just disabling a service.
- `pet name` / `pet revive` get their answer by re-reading `state.json` and waiting
  for `last_event` to change. Simple, but it ties the CLI to that field.
- The Pi-health reader lives in `pet/sources.py` though the device menu uses it too.
- `pet` (the CLI status) doesn't ask MPD, so with music playing it can show
  "sleeping" while the e-ink shows awake.
- MPD listens on the whole network without a password (so phone remotes work).
  Fine at home; on a shared network anyone there could change the music.

## Growing past the pet

The order she'll probably want, each step reversible:

1. **Change it** (missions 08–09): numbers in `rules.toml`, cravings in
   `curriculum.toml`, faces in `faces.py`, screens in `render.py`. `pet preview`
   shows the result without touching the screen; `git diff` / `git checkout` undo.
2. **Add to it**: a menu entry is one `Item(...)` in `App.root_items()`; a new
   screen is a function in `render.py` returning a 250×122 image; a new mood is a
   face plus a rule in `mood.py`. The tests (`python3 -m unittest discover -s tests -t .`)
   walk every menu item and check nothing is cut off.
3. **Build beside it**: her own scripts, `~/.config/systemd/user/` services
   (mission 07), web servers, I²C sensors. None of it touches the pet. MPD, the
   hotspot safety net and battery protection are independent services.
4. **Take the screen over**: `sudo systemctl disable --now pet-screen`. Music keeps
   playing (`mpc`), the hotspot and safe shutdown keep working, and the e-ink keeps
   its last picture. Her own program can then drive the panel. She's in the `spi`
   and `gpio` groups, so no root needed. Run it with `/opt/pi-pet/venv/bin/python`
   (it has `pipet` installed):
   ```python
   from pipet.ui.display import EpdDisplay     # the same driver the pet used
   from pipet.ui import render
   img, draw = render.new_canvas()             # 250×122, white
   draw.text((10, 40), "my screen now", font=render.font(20, bold=True), fill=0)
   screen = EpdDisplay()
   screen.show(img)
   screen.close()                              # panel to sleep; the picture stays
   ```
   Point the button at her own script:
   `echo "set_button_shell single /home/<her>/bin/tap.sh" | nc -q 1 127.0.0.1 8423`
   (or the web page on port 8421). pisugar-server runs it **as root**, so keep it short.
5. **Retire the pet completely**: `sudo rm /etc/pi-pet/pet-hook.bash` (the lines in
   `/etc/bash.bashrc` and `~/.bashrc` check for it first, so they go quiet; remove them
   too to be tidy), then delete `~/.local/state/pet` and `~/.pet`. To keep the music and
   device menu without the pet, the seam is the `engine` that `App` receives. Only
   these use it: `render()` (the home screen), `on_tick()`, `run()` (`poll`, `save`),
   `press()` (`activity`), `handle_request()` and the **Pet ›** submenu (`pet_items()`).

## Not verified on hardware

The tests cover the logic, the hook in a real bash, the MPD and PiSugar protocols
(against fakes) and every menu path. What only the real device can prove is listed as
**VERIFY** in [builder-notes.md](builder-notes.md): display orientation and driver,
the hook in LXTerminal and over SSH, PiSugar gestures and charging flag, MPD
through PipeWire with nobody logged in, and battery life. Also check there that
the hotspot appears with no known Wi-Fi (now `journalctl -u pet-hotspot`). The
setup scripts were written for Raspberry Pi OS Bookworm; if the card gets a newer
release, run the whole bench checklist, not only the VERIFY items.
