"""Every path, name and number the rest of the code uses, in one place.

Want to change how the device behaves? Start reading here.
(The pet's game rules live in pipet/pet/rules.toml.)
Values can be overridden with environment variables, handy on a laptop.
"""
import os
from pathlib import Path


def _load_settings_file(path: Path = Path("/etc/default/pi-pet")) -> None:
    """Read KEY=value lines from /etc/default/pi-pet (written by the setup scripts)."""
    try:
        for line in path.read_text().splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and not key.startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip('"'))
    except OSError:
        pass


_load_settings_file()


def _env_path(name: str, default: str) -> Path:
    return Path(os.environ.get(name, default)).expanduser()


# Whose terminal the pet listens to. The screen service runs as root (it needs the
# display hardware), so it must be told which user's home to look in.
PET_USER = os.environ.get("PET_USER", os.environ.get("SUDO_USER") or os.environ.get("USER", "pi"))


def _home() -> Path:
    try:
        import pwd
        return Path(pwd.getpwnam(PET_USER).pw_dir)
    except (KeyError, ImportError):
        return Path.home()


PET_HOME = _env_path("PET_HOME", str(_home()))
STATE_DIR = _env_path("PET_STATE_DIR", str(PET_HOME / ".local/state/pet"))
STATE_FILE = STATE_DIR / "state.json"          # the pet's "brain"
COMMAND_LOG = STATE_DIR / "commands.log"       # written by the shell hook
RESCUE_DIR = PET_HOME / ".pet"                 # where the rescue puzzle hides its clues

# The screen listens on this socket for button presses.
RUN_DIR = _env_path("PET_RUN_DIR", "/run/pipet")
EVENT_SOCKET = RUN_DIR / "events.sock"

# pisugar-server: the one program that talks to the battery chip.
PISUGAR_HOST = "127.0.0.1"
PISUGAR_PORT = 8423

# MPD: the music server (runs as her user). The screen and phone apps are remotes for it.
MPD_HOST = os.environ.get("PET_MPD_HOST", "localhost")
MPD_PORT = 6600

# Wi-Fi
WIFI_IFACE = "wlan0"
HOTSPOT_CONNECTION = "pi-pet-hotspot"
HOTSPOT_SSID = "pi-pet"
HOTSPOT_PSK_FILE = _env_path("PET_HOTSPOT_PSK", "/etc/pi-pet/hotspot.psk")

# Display (Waveshare 2.13" V4: 250 x 122 pixels, black and white)
SCREEN_W, SCREEN_H = 250, 122
ROTATE_180 = os.environ.get("PET_ROTATE_180", "0") == "1"   # set if the screen is upside down
FULL_REFRESH_EVERY = 20       # partial refreshes before a full one (clears e-ink "ghosting")

# Timing (seconds)
TICK = 60                     # how often the pet checks on the Pi and updates its stats
MIN_REDRAW_GAP = 3            # e-ink is slow: never redraw more often than this
MENU_TIMEOUT = 30             # menu closes by itself after this long without a press
