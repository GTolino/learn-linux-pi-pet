"""Stand-ins for the two servers the screen talks to, so tests run on a laptop.

FakeMPD      speaks the MPD protocol (port 6600 on the Pi): same greeting, same
             'Key: value' lines, tags capitalised like real MPD ('Title:'), 'ACK'
             errors, blocking 'idle'. It rejects the old pre-0.21 `list album
             artist X` syntax, so the tests prove we use filter expressions.
FakePiSugar  speaks pisugar-server's text protocol (port 8423), with switches to
             act like a newer model or a PiSugar 2 Pro.
"""
import re
import shlex
import socket
import socketserver
import threading


class _Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def _start(handler_cls, owner):
    server = _Server(("127.0.0.1", 0), handler_cls)
    server.owner = owner
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


# --- MPD -----------------------------------------------------------------------------

SONGS = [
    # file, Title, [Artists], Album, duration
    ("Daft Punk/Discovery/01.mp3", "One More Time", ["Daft Punk"], "Discovery", 320.4),
    ("Daft Punk/Discovery/02.mp3", "Aerodynamic", ["Daft Punk"], "Discovery", 212.0),
    ('GnR/Appetite/01.mp3', "Welcome to the Jungle", ['Guns "N" Roses'], 'Appetite "Live"', 271.5),
    ("Duets/x.mp3", "Under Pressure", ["Queen", "David Bowie"], "Hot Space", 248.0),
    ("untagged/track07.mp3", None, [], None, 180.0),            # an MP3 with no tags
]

_FILTER_PART = re.compile(r'\((\w+) == "((?:[^"\\]|\\.)*)"\)')


def _parse_filter(expr: str):
    parts = _FILTER_PART.findall(expr)
    if not parts:
        raise ValueError(f"bad filter {expr!r}")
    return {tag.lower(): re.sub(r"\\(.)", r"\1", value) for tag, value in parts}


def _matches(song, flt):
    """Like real MPD: an empty value matches songs that don't have the tag."""
    _, title, artists, album, _ = song
    for tag, value in flt.items():
        if tag == "artist" and value not in (artists or [""]):
            return False
        if tag == "album" and value != (album or ""):
            return False
        if tag == "title" and value != (title or ""):
            return False
    return True


class FakeMPD:
    def __init__(self):
        self.queue, self.pos, self.state = [], -1, "stop"
        self.volume, self.random, self.repeat, self.elapsed = 50, 0, 0, 12.3
        self.playlists = {"chill": [0, 1]}
        self.commands = []                 # every command received, for assertions
        self.changed = threading.Condition()
        self.pending = set()
        self.server = _start(self._handler(), self)
        self.port = self.server.server_address[1]

    def stop(self):
        self.server.shutdown()
        self.server.server_close()

    def _notify(self, *subsystems):
        with self.changed:
            self.pending.update(subsystems)
            self.changed.notify_all()

    # One method per MPD command. Return a list of 'Key: value' lines.
    def cmd_status(self):
        lines = [f"volume: {self.volume}", f"repeat: {self.repeat}", f"random: {self.random}",
                 "single: 0", "consume: 0", "playlist: 2", f"playlistlength: {len(self.queue)}",
                 f"state: {self.state}"]
        if 0 <= self.pos < len(self.queue):
            song = SONGS[self.queue[self.pos]]
            lines += [f"song: {self.pos}", f"songid: {self.pos + 1}",
                      f"elapsed: {self.elapsed:.3f}", f"duration: {song[4]:.3f}"]
        return lines

    def cmd_currentsong(self):
        if not 0 <= self.pos < len(self.queue):
            return []
        f, title, artists, album, dur = SONGS[self.queue[self.pos]]
        lines = [f"file: {f}", "Last-Modified: 2026-11-01T10:00:00Z"]
        if title:
            lines.append(f"Title: {title}")
        lines += [f"Artist: {a}" for a in artists]
        if album:
            lines.append(f"Album: {album}")
        return lines + [f"Time: {int(dur)}", f"duration: {dur:.3f}", f"Pos: {self.pos}", f"Id: {self.pos + 1}"]

    def cmd_list(self, tag, *rest):
        if len(rest) > 1:
            raise ValueError("old list syntax rejected (use a filter expression)")
        flt = _parse_filter(rest[0]) if rest else {}
        values = []
        for s in SONGS:
            if not _matches(s, flt):
                continue
            # real MPD lists "" for songs without the tag
            vals = (s[2] or [""]) if tag.lower() == "artist" else [s[3] or ""] if tag.lower() == "album" else []
            values += [v for v in vals if v not in values]
        key = tag.capitalize()
        return [f"{key}: {v}" for v in values]

    def cmd_findadd(self, expr):
        flt = _parse_filter(expr)
        self.queue += [i for i, s in enumerate(SONGS) if _matches(s, flt)]
        self._notify("playlist")
        return []

    def cmd_add(self, uri):
        self.queue += list(range(len(SONGS)))
        self._notify("playlist")
        return []

    def cmd_clear(self):
        self.queue, self.pos, self.state = [], -1, "stop"
        self._notify("playlist", "player")
        return []

    def cmd_play(self, pos="0"):
        if self.queue:
            self.pos = self.pos if self.pos >= 0 else int(pos)
            self.state = "play"
            self._notify("player")
        return []

    def cmd_pause(self, flag=None):
        if self.state != "stop":
            if flag is None:
                flag = "1" if self.state == "play" else "0"
            self.state = "pause" if flag == "1" else "play"
            self._notify("player")
        return []

    def cmd_next(self):
        if self.state == "stop":
            raise ValueError("Not playing")          # what real MPD answers
        if self.queue:
            self.pos = (self.pos + 1) % len(self.queue)
            self.elapsed = 0
            self._notify("player")
        return []

    def cmd_previous(self):
        if self.state == "stop":
            raise ValueError("Not playing")
        if self.queue:
            self.pos = max(0, self.pos - 1)
            self._notify("player")
        return []

    def cmd_setvol(self, v):
        self.volume = int(v)
        self._notify("mixer")
        return []

    def cmd_random(self, v):
        self.random = int(v)
        self._notify("options")
        return []

    def cmd_repeat(self, v):
        self.repeat = int(v)
        self._notify("options")
        return []

    def cmd_update(self, *uri):
        self._notify("database")
        return ["updating_db: 1"]

    def cmd_listplaylists(self):
        out = []
        for name in self.playlists:
            out += [f"playlist: {name}", "Last-Modified: 2026-11-01T10:00:00Z"]
        return out

    def cmd_load(self, name):
        self.queue += self.playlists[name]
        self._notify("playlist")
        return []

    def cmd_ping(self):
        return []

    def _handler(fake_self):
        class Handler(socketserver.StreamRequestHandler):
            def handle(self):
                fake = fake_self
                self.wfile.write(b"OK MPD 0.23.5\n")
                for raw in self.rfile:
                    line = raw.decode().rstrip("\n")
                    try:
                        parts = shlex.split(line)
                    except ValueError:
                        self.wfile.write(b"ACK [2@0] {} bad quoting\n")
                        continue
                    if not parts:
                        continue
                    name, args = parts[0], parts[1:]
                    fake.commands.append(parts)
                    if name == "close":
                        return
                    if name == "idle":
                        wanted = set(args) or {"player", "mixer", "options", "playlist", "database"}
                        with fake.changed:
                            while not (fake.pending & wanted):
                                fake.changed.wait()
                            hit = fake.pending & wanted
                            fake.pending -= hit
                        self.wfile.write("".join(f"changed: {s}\n" for s in sorted(hit)).encode() + b"OK\n")
                        continue
                    method = getattr(fake, "cmd_" + name, None)
                    try:
                        if method is None:
                            raise ValueError(f'unknown command "{name}"')
                        out = method(*args)
                        self.wfile.write("".join(l + "\n" for l in out).encode() + b"OK\n")
                    except Exception as e:
                        self.wfile.write(f"ACK [2@0] {{{name}}} {e}\n".encode())
                    self.wfile.flush()
        return Handler


# --- pisugar-server -----------------------------------------------------------------

class FakePiSugar:
    """new_model=True answers battery_power_plugged; False acts like a PiSugar 2 Pro
    (only battery_charging). silent_unknown=True: unknown commands get no reply at all."""

    def __init__(self, percent=87.42, plugged=True, new_model=False, silent_unknown=False,
                 accepts_set_prefix=False):
        self.percent, self.plugged = percent, plugged
        self.new_model, self.silent_unknown = new_model, silent_unknown
        self.accepts_set_prefix = accepts_set_prefix
        self.settings = {}
        self.received = []
        self.server = _start(self._handler(), self)
        self.port = self.server.server_address[1]

    def stop(self):
        self.server.shutdown()
        self.server.server_close()

    def answer(self, line):
        self.received.append(line)
        p = line.split()
        if p[:2] == ["get", "battery"]:
            return f"battery: {self.percent}"
        if p[:2] == ["get", "model"]:
            return "model: PiSugar 2 Pro"
        if p[:2] == ["get", "battery_charging"]:
            return f"battery_charging: {str(self.plugged).lower()}"
        if p[:2] == ["get", "battery_power_plugged"] and self.new_model:
            return f"battery_power_plugged: {str(self.plugged).lower()}"
        if p[0] in ("set_button_enable", "set_button_shell"):
            self.settings[(p[0], p[1])] = " ".join(p[2:])
            return f"{p[0]}: done"
        name = p[0][4:] if p[0].startswith("set_") else p[0]
        if name in ("safe_shutdown_level", "safe_shutdown_delay") and len(p) == 2:
            if p[0].startswith("set_") and not self.accepts_set_prefix:
                return None
            self.settings[name] = p[1]
            return f"{name}: done"
        if p[0] == "get" and p[1] in ("safe_shutdown_level", "safe_shutdown_delay"):
            return f"{p[1]}: {self.settings.get(p[1], 0)}"
        return None

    def _handler(fake_self):
        class Handler(socketserver.StreamRequestHandler):
            def handle(self):
                for raw in self.rfile:
                    reply = fake_self.answer(raw.decode().strip())
                    if reply is None:
                        if fake_self.silent_unknown:
                            continue
                        reply = "Invalid request."
                    self.wfile.write((reply + "\n").encode())
                    self.wfile.flush()
        return Handler


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
