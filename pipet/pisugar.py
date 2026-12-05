"""Talk to pisugar-server, the background service that owns the PiSugar battery.

pisugar-server speaks a tiny text protocol on port 8423, one line per request.
Try it yourself:

    echo "get battery" | nc -q 1 127.0.0.1 8423
    -> battery: 78.53

Docs: https://github.com/PiSugar/pisugar-power-manager-rs
"""
import socket
from dataclasses import dataclass
from typing import Optional

from pipet import config


@dataclass
class Battery:
    percent: int
    plugged: bool      # USB-C power connected (charging or full)


def send(command: str, timeout: float = 1.5) -> str:
    """Send one command, return the first line of the reply ('' if none)."""
    with socket.create_connection((config.PISUGAR_HOST, config.PISUGAR_PORT), timeout=timeout) as s:
        s.sendall((command + "\n").encode())
        buffer = ""
        try:
            while "\n" not in buffer:
                chunk = s.recv(256).decode(errors="replace")
                if not chunk:
                    break
                buffer += chunk
        except socket.timeout:
            pass
    return buffer.strip().splitlines()[0] if buffer.strip() else ""


def query(command: str) -> str:
    """Ask a `get ...` question, return just the value: 'get battery' -> '78.53'."""
    key = command.split()[1]
    reply = send(command)
    if not reply.startswith(key + ":"):
        raise RuntimeError(f"pisugar-server: {command!r} -> {reply!r}")
    return reply.split(":", 1)[1].strip()


# Newer PiSugar models answer `battery_power_plugged`; older ones (like the 2 Pro)
# may only answer `battery_charging`. We try both and remember which one works.
_PLUGGED_COMMANDS = ["get battery_power_plugged", "get battery_charging"]


def _plugged() -> bool:
    for cmd in list(_PLUGGED_COMMANDS):
        try:
            value = query(cmd)
        except (OSError, RuntimeError):
            continue
        if _PLUGGED_COMMANDS[0] != cmd:          # remember the one that worked
            _PLUGGED_COMMANDS.remove(cmd)
            _PLUGGED_COMMANDS.insert(0, cmd)
        return value.lower() == "true"
    return False


def battery() -> Optional[Battery]:
    """Battery status, or None if pisugar-server isn't answering."""
    try:
        percent = round(float(query("get battery")))
    except (OSError, RuntimeError, ValueError):
        return None
    return Battery(max(0, min(100, percent)), _plugged())


def setup_buttons(pet_cmd: str = "/usr/local/bin/pet") -> bool:
    """Point the PiSugar button gestures at `pet button ...`. Run once at provisioning.

    Returns False if something didn't stick; then set it in the web UI (port 8421).
    """
    ok = True
    try:
        for gesture in ("single", "double", "long"):
            print(f"  {gesture:6} enable -> {send(f'set_button_enable {gesture} 1')!r}")
            print(f"  {gesture:6} shell  -> {send(f'set_button_shell {gesture} {pet_cmd} button {gesture}')!r}")
        # Shut down cleanly before the battery is empty (protects the SD card).
        # The docs show both spellings, so try one and check it stuck.
        for name, value in (("safe_shutdown_level", "5"), ("safe_shutdown_delay", "30")):
            for cmd in (f"set_{name} {value}", f"{name} {value}"):
                send(cmd)
                try:
                    if float(query(f"get {name}")) == float(value):
                        print(f"  {name} = {value}")
                        break
                except (RuntimeError, ValueError):
                    pass
            else:
                print(f"  !! could not set {name}")
                ok = False
    except OSError as e:
        print(f"  !! pisugar-server not reachable: {e}")
        return False
    return ok
