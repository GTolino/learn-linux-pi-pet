"""The music side: a thin wrapper around MPD (Music Player Daemon).

MPD plays the music. This screen, `ncmpcpp` in the terminal and phone apps are
all just remote controls talking to MPD on port 6600, so they always agree on
what is playing.

DemoPlayer pretends to be MPD, so the screen can be developed on a laptop.
"""
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, List

from pipet import config


@dataclass
class Track:
    title: str = ""
    artist: str = ""
    album: str = ""
    elapsed: float = 0.0
    duration: float = 0.0


@dataclass
class PlayerState:
    state: str = "stop"          # "play", "pause" or "stop"
    track: Track = field(default_factory=Track)
    position: int = 0            # 1-based number in the queue
    queue_length: int = 0
    volume: int = 0
    shuffle: bool = False
    repeat: bool = False


def _lower_keys(d: dict) -> dict:
    """MPD sends tags as 'Artist:', 'Title:'...; make lookups case-insensitive."""
    return {k.lower(): v for k, v in d.items()}


def _text(value) -> str:
    """A tag can appear more than once (two artists): MPD then gives a list."""
    return ", ".join(value) if isinstance(value, list) else (value or "")


def _filter(**tags: str) -> str:
    """Build an MPD filter expression: (artist == "Daft Punk").

    Quotes and backslashes inside the value must be escaped with a backslash,
    so an artist called  Guns "N" Roses  can't break the command.
    """
    def esc(v: str) -> str:
        return v.replace("\\", "\\\\").replace('"', '\\"')
    parts = [f'({tag} == "{esc(value)}")' for tag, value in tags.items()]
    return parts[0] if len(parts) == 1 else "(" + " AND ".join(parts) + ")"


def _values(rows, key: str) -> List[str]:
    """MPD's `list` answer differs between library versions; normalise it.

    MPD answers "" for songs that don't have the tag (an M4A or MP3 with no
    artist, say). It's kept, sorted last, so those songs can still be found:
    the filter (artist == "") matches exactly them.
    """
    out = []
    for row in rows:
        value = _lower_keys(row).get(key) if isinstance(row, dict) else row
        if isinstance(value, list):
            out.extend(value)
        elif value is not None:
            out.append(value)
    return sorted(set(out), key=lambda v: (v == "", v.lower()))


class MpdPlayer:
    """The real thing: talks to MPD on port 6600."""

    def __init__(self, host: str = config.MPD_HOST, port: int = config.MPD_PORT):
        import mpd  # imported here so the demo works without python-mpd2
        self._mpd = mpd
        self.host, self.port = host, port
        self.client = None
        self._lock = threading.Lock()

    def _connect(self):
        client = self._mpd.MPDClient()
        client.timeout = 5
        client.connect(self.host, self.port)
        return client

    def _call(self, name: str, *args):
        """Run an MPD command, reconnecting once if the connection had dropped.

        Only a dropped connection is retried (the command never reached MPD).
        A timeout or an error from MPD itself is passed on, so a command like
        `next` can never run twice and skip two songs.
        """
        with self._lock:
            for attempt in (1, 2):
                try:
                    if self.client is None:
                        self.client = self._connect()
                    return getattr(self.client, name)(*args)
                except self._mpd.CommandError:
                    raise                           # MPD said no: the connection is fine
                except Exception as e:
                    self.client = None              # start again with a fresh connection
                    dropped = (isinstance(e, (self._mpd.ConnectionError, OSError))
                               and not isinstance(e, TimeoutError))
                    if attempt == 2 or not dropped:
                        raise

    # --- reading -----------------------------------------------------------
    def status(self) -> PlayerState:
        """What's playing, and the settings (volume, shuffle...)."""
        st = self._call("status")
        song = _lower_keys(self._call("currentsong"))
        # Song info comes from the tags inside the music file (ID3 tags in an MP3),
        # read by MPD when it scanned ~/Music. No title tag? Show the file name.
        title = _text(song.get("title")) or _text(song.get("file")).rsplit("/", 1)[-1]
        return PlayerState(
            state=st.get("state", "stop"),
            track=Track(title=title, artist=_text(song.get("artist")), album=_text(song.get("album")),
                        elapsed=float(st.get("elapsed", 0)), duration=float(st.get("duration", 0))),
            position=int(st.get("song", -1)) + 1,
            queue_length=int(st.get("playlistlength", 0)),
            volume=int(st.get("volume", 0)) if st.get("volume", "-1") != "-1" else 0,
            shuffle=st.get("random") == "1",
            repeat=st.get("repeat") == "1",
        )

    def artists(self) -> List[str]:
        """Every artist in ~/Music, A to Z."""
        return _values(self._call("list", "artist"), "artist")

    def albums(self, artist: str) -> List[str]:
        return _values(self._call("list", "album", _filter(artist=artist)), "album")

    def playlists(self) -> List[str]:
        return sorted((_lower_keys(p)["playlist"] for p in self._call("listplaylists")), key=str.lower)

    # --- controlling --------------------------------------------------------
    def toggle(self) -> None:
        """Play/pause, or start playing if stopped."""
        state = self._call("status").get("state")
        if state == "play":
            self._call("pause", 1)
        elif state == "pause":
            self._call("pause", 0)
        else:
            self._call("play")

    def pause(self) -> None: self._call("pause", 1)
    def next(self) -> None:
        """Skip to the next song. MPD refuses while stopped ("Not playing"): play instead."""
        self._skip("next")

    def previous(self) -> None:
        self._skip("previous")

    def _skip(self, command: str) -> None:
        if self._call("status").get("state") == "stop":
            self._call("play")                  # an empty queue: MPD quietly does nothing
        else:
            self._call(command)
    def set_volume(self, v: int) -> None: self._call("setvol", v)
    def set_shuffle(self, on: bool) -> None: self._call("random", int(on))
    def set_repeat(self, on: bool) -> None: self._call("repeat", int(on))
    def rescan(self) -> None: self._call("update")

    def _replace_queue(self, filter_expr: str = "") -> None:
        """Empty the queue, fill it with the songs matching filter_expr (all if empty), play."""
        self._call("clear")
        if filter_expr:
            self._call("findadd", filter_expr)
        else:
            self._call("add", "/")
        self._call("play")

    def play_everything(self) -> None:
        self.set_shuffle(True)
        self._replace_queue()

    def play_artist(self, artist: str) -> None: self._replace_queue(_filter(artist=artist))
    def play_album(self, artist: str, album: str) -> None:
        self._replace_queue(_filter(artist=artist, album=album))

    def play_playlist(self, name: str) -> None:
        self._call("clear")
        self._call("load", name)
        self._call("play")

    # --- change notifications ----------------------------------------------
    def watch(self, on_change: Callable[[], None]) -> None:
        """Call on_change() whenever something changes (song, pause, volume...).

        Uses MPD's `idle` command on a second connection: it waits until MPD
        says "something changed", so we never have to poll.
        """
        def loop():
            while True:
                client = None
                try:
                    client = self._mpd.MPDClient()
                    client.connect(self.host, self.port)      # no timeout: idle waits as long as it takes
                    while True:
                        client.idle("player", "mixer", "options", "playlist", "database")
                        on_change()
                except Exception:
                    if client is not None:
                        try:
                            client.disconnect()
                        except Exception:
                            pass
                    time.sleep(3)                             # MPD restarting? try again soon
        threading.Thread(target=loop, daemon=True, name="mpd-idle").start()


class DemoPlayer:
    """Fake MPD with a few made-up songs, for running the screen on a laptop."""

    LIBRARY = {
        "Daft Punk": {"Discovery": ["One More Time", "Aerodynamic", "Digital Love"]},
        "Queen": {"A Night at the Opera": ["Bohemian Rhapsody", "Love of My Life"]},
        "Radiohead": {"OK Computer": ["Airbag", "Paranoid Android", "Karma Police"]},
        "The Prodigy": {"The Fat of the Land": ["Breathe", "Firestarter"]},
        "Massive Attack": {"Mezzanine": ["Angel", "Teardrop"]},
        "Aphex Twin": {"Selected Ambient Works 85-92": ["Xtal", "Ageispolis"]},
    }

    def __init__(self):
        self.s = PlayerState(state="play", volume=70, position=1)
        self.queue = []
        self.play_everything()
        self.s.track.elapsed = 134

    def status(self) -> PlayerState:
        return self.s

    def artists(self): return sorted(self.LIBRARY)
    def albums(self, artist): return sorted(self.LIBRARY.get(artist, {}))
    def playlists(self): return ["Chill", "Coding", "Gym"]

    def _load(self, tracks):
        self.queue = tracks
        self.s.position, self.s.queue_length, self.s.state = 1, len(tracks), "play"
        self._show()

    def _show(self):
        artist, album, title = self.queue[self.s.position - 1]
        self.s.track = Track(title, artist, album, 0, 231)

    def toggle(self): self.s.state = "pause" if self.s.state == "play" else "play"
    def pause(self): self.s.state = "pause"
    def next(self): self.s.position = self.s.position % len(self.queue) + 1; self._show()
    def previous(self): self.s.position = max(1, self.s.position - 1); self._show()
    def set_volume(self, v): self.s.volume = v
    def set_shuffle(self, on): self.s.shuffle = on
    def set_repeat(self, on): self.s.repeat = on
    def rescan(self): pass
    def play_everything(self): self.s.shuffle = True; self._load(self._tracks())
    def play_artist(self, artist): self._load(self._tracks(artist))
    def play_album(self, artist, album): self._load(self._tracks(artist, album))
    def play_playlist(self, name): self._load(self._tracks()[:5])

    def _tracks(self, only_artist=None, only_album=None):
        return [(a, al, t) for a, albums in self.LIBRARY.items() for al, ts in albums.items()
                for t in ts if only_artist in (None, a) and only_album in (None, al)]

    def watch(self, on_change): pass
