"""Wi-Fi, using NetworkManager's command line tool `nmcli`.

Raspberry Pi OS uses NetworkManager. It remembers every network you save and
joins whichever one is in range. If none is around, we can start our own hotspot
so a phone can still reach the Pi.
"""
import re
import socket
import subprocess
import time
from dataclasses import dataclass
from typing import List, Optional

from pipet import config


def _run(*cmd: str, check: bool = False) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, check=check)
    except FileNotFoundError:
        # e.g. NetworkManager not installed: report failure instead of crashing
        return subprocess.CompletedProcess(cmd, 127, "", f"{cmd[0]}: command not found")


def _wifi_state() -> str:
    """'connected', 'disconnected', 'unavailable'... ('' if unknown)."""
    out = _run("nmcli", "-t", "-f", "DEVICE,STATE", "device").stdout
    for line in out.splitlines():
        dev, _, state = line.partition(":")
        if dev == config.WIFI_IFACE:
            return state.split(" ")[0]
    return ""


def hotspot_if_offline(wait_seconds: int = 60) -> str:
    """At boot: give saved networks time to connect; if none did, start the hotspot.

    Returns 'connected', 'hotspot' or 'offline'. Run at boot by pet-hotspot.service
    (`pet wifi fallback`), on its own, so it keeps working even without the pet.
    """
    deadline = time.monotonic() + wait_seconds
    while time.monotonic() < deadline:
        if _wifi_state() == "connected":
            return "connected"
        time.sleep(3)
    return "hotspot" if start_hotspot() else "offline"


def start_hotspot() -> bool:
    try:
        psk = config.HOTSPOT_PSK_FILE.read_text().strip()
    except OSError:
        return False
    result = _run("nmcli", "device", "wifi", "hotspot", "ifname", config.WIFI_IFACE,
                  "con-name", config.HOTSPOT_CONNECTION,
                  "ssid", config.HOTSPOT_SSID, "password", psk)
    # Don't let the hotspot start by itself on the next boot; we decide that here.
    _run("nmcli", "connection", "modify", config.HOTSPOT_CONNECTION, "connection.autoconnect", "no")
    return result.returncode == 0


# --- saved networks ---------------------------------------------------------------
# NetworkManager remembers every network you add and joins whichever one is in
# range. Nothing needs reinstalling to go somewhere new: add the network once.

@dataclass
class SavedNetwork:
    name: str          # NetworkManager's name for the connection (Raspberry Pi Imager's is "preconfigured")
    ssid: str          # the network's real name
    active: bool
    uuid: str = ""     # NetworkManager's unique id: two connections can have the same name


def _terse_fields(line: str) -> List[str]:
    """Split `nmcli -t` output: fields are ':'-separated, and ':' inside a value is '\\:'."""
    return [f.replace("\\:", ":").replace("\\\\", "\\") for f in re.split(r"(?<!\\):", line)]


def _ssid_of(connection: str) -> str:
    """The Wi-Fi network name a saved connection joins ('' if unknown)."""
    return _run("nmcli", "-g", "802-11-wireless.ssid", "connection", "show", connection).stdout.strip()


def saved_networks() -> List[SavedNetwork]:
    out = _run("nmcli", "-t", "-f", "NAME,UUID,TYPE,ACTIVE", "connection", "show").stdout
    nets = []
    for line in out.splitlines():
        name, uuid, kind, active = (_terse_fields(line) + ["", "", "", ""])[:4]
        if kind != "802-11-wireless" or name == config.HOTSPOT_CONNECTION:
            continue
        nets.append(SavedNetwork(name, _ssid_of(uuid or name) or name, active == "yes", uuid))
    return nets


def connect(name: str) -> bool:
    return _run("nmcli", "--wait", "30", "connection", "up", name).returncode == 0


def password_problem(password: str) -> Optional[str]:
    """Why NetworkManager would refuse this Wi-Fi password, or None if it's fine.
    WPA passwords are 8 to 63 characters (or exactly 64 hex digits). Empty = open network."""
    if not password or 8 <= len(password) <= 63:
        return None
    if len(password) == 64 and all(c in "0123456789abcdefABCDEF" for c in password):
        return None
    return f"Wi-Fi passwords are 8 to 63 characters; that one has {len(password)}."


def add_network(ssid: str, password: str) -> bool:
    """Save a network. If one with this name is already saved, it's replaced, but only
    once the new one is safely added: a typo never leaves the Pi without its Wi-Fi."""
    if not ssid or password_problem(password):
        return False
    old = [n for n in saved_networks() if ssid in (n.ssid, n.name)]
    cmd = ["nmcli", "connection", "add", "type", "wifi", "ifname", config.WIFI_IFACE,
           "con-name", ssid, "ssid", ssid, "connection.autoconnect", "yes"]
    if password:
        cmd += ["wifi-sec.key-mgmt", "wpa-psk", "wifi-sec.psk", password]
    if _run(*cmd).returncode != 0:
        return False
    for n in old:
        _run("nmcli", "connection", "delete", n.uuid or n.name)
    return True


def forget_network(ssid: str) -> int:
    gone = 0
    for n in saved_networks():
        if ssid in (n.ssid, n.name):
            gone += _run("nmcli", "connection", "delete", n.uuid or n.name).returncode == 0
    return gone


# --- status, for the screen and `pet` --------------------------------

@dataclass
class NetStatus:
    wifi: str                  # network name, "hotspot", or "off"
    wifi_ip: Optional[str]
    eth_ip: Optional[str]
    hotspot_password: Optional[str] = None


def _ip_of(iface: str) -> Optional[str]:
    out = _run("ip", "-4", "-o", "addr", "show", iface).stdout
    for part in out.split():
        if "/" in part and part[0].isdigit():
            return part.split("/")[0]
    return None


def status() -> NetStatus:
    active = _run("nmcli", "-t", "-f", "NAME,DEVICE", "connection", "show", "--active").stdout
    wifi = "off"
    for line in active.splitlines():
        name, dev = (_terse_fields(line) + ["", ""])[:2]
        if dev == config.WIFI_IFACE:
            # show the network's real name, not the connection's ("preconfigured")
            wifi = "hotspot" if name == config.HOTSPOT_CONNECTION else _ssid_of(name) or name
    psk = None
    if wifi == "hotspot":
        try:
            psk = config.HOTSPOT_PSK_FILE.read_text().strip()
        except OSError:
            pass
    return NetStatus(wifi, _ip_of(config.WIFI_IFACE), _ip_of("eth0"), psk)


def hostname() -> str:
    return socket.gethostname()
