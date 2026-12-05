"""How a button press gets from pisugar-server to the screen.

    PiSugar button -> pisugar-server -> runs `pet button single`
                   -> this file sends "single" to a Unix socket
    `pet name Mochi`  -> sends "cmd:name Mochi" the same way
                   -> the screen (pet-screen.service, listening on that socket) reacts

A Unix socket is like a network port, but it is a file on disk and only
programs on this computer can use it.
"""
import os
import socket
from pathlib import Path

from pipet import config


def send(event: str, path: Path = config.EVENT_SOCKET) -> bool:
    """Send an event to the screen. Returns False if the screen isn't running."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
            s.sendto(event.encode(), str(path))
        return True
    except OSError:
        return False


class Listener:
    """The receiving end, used by the screen."""

    def __init__(self, path: Path = config.EVENT_SOCKET):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            path.unlink()
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.sock.bind(str(path))
        os.chmod(path, 0o666)

    def receive(self) -> str:
        """Block until an event arrives."""
        data, _ = self.sock.recvfrom(512)
        # errors="replace": a garbled message must not stop the screen hearing the button
        return data.decode(errors="replace").strip()

    def close(self) -> None:
        self.sock.close()
        if self.path.exists():
            self.path.unlink()
