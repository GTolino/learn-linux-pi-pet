"""Where the pet gets its information. Everything here is something you can look at yourself:

    commands.log           what the shell hook wrote   ->  tail -f ~/.local/state/pet/commands.log
    /sys/class/thermal     CPU temperature             ->  cat /sys/class/thermal/thermal_zone0/temp
    /proc/loadavg          how busy the CPU is         ->  cat /proc/loadavg
    /proc/stat             CPU time counters           ->  head -1 /proc/stat
    /proc/meminfo          memory                      ->  free -h
    /proc/<number>/        one folder per process      ->  ls /proc
    vcgencmd get_throttled power problems              ->  vcgencmd get_throttled
"""
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

from pipet.pet.state import CommandEvent

# Programs that are always running in the background: starting them doesn't count.
SHELLS = {"bash", "sh", "zsh", "dash", "sudo", "su", "login", "sshd", "tmux", "screen"}
CLOCK_TICKS = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100   # /proc times are in these


def parse_line(line: str) -> Optional[CommandEvent]:
    """'1733412000<TAB>0<TAB>p<TAB>ls grep' -> CommandEvent. Bad lines -> None."""
    parts = line.rstrip("\n").split("\t")
    if len(parts) != 4:
        return None
    ts, code, flags, names = parts
    try:
        when = float(ts)
        if not 0 <= when < 1e11:      # not a real time (nan, inf, year 5000...): skip it
            return None
        return CommandEvent(ts=when, exit_code=int(code), names=names.split(),
                            pipe="p" in flags, redirect="r" in flags, sudo="s" in flags)
    except ValueError:
        return None


class CommandLog:
    """Reads new lines from commands.log, remembering where it stopped.

    Handles: half-written last lines (waits for the rest), and the file being
    deleted or emptied (starts again from the top).
    """

    def __init__(self, path: Path, offset: int = 0, inode: int = 0):
        self.path, self.offset, self.inode = Path(path), offset, inode

    @classmethod
    def at_end(cls, path: Path) -> "CommandLog":
        """A reader that skips everything already in the log (for a brand-new pet)."""
        try:
            st = Path(path).stat()
            return cls(path, st.st_size, st.st_ino)
        except OSError:
            return cls(path)

    def read_new(self) -> List[CommandEvent]:
        """The commands written since the last call."""
        try:
            st = self.path.stat()
        except OSError:
            return []
        if st.st_ino != self.inode or st.st_size < self.offset:
            self.inode, self.offset = st.st_ino, 0        # new or truncated file
        if st.st_size == self.offset:
            return []
        with open(self.path, "rb") as f:
            f.seek(self.offset)
            data = f.read()
        end = data.rfind(b"\n") + 1                        # only complete lines
        self.offset += end
        lines = data[:end].decode(errors="replace").splitlines()
        return [ev for ev in map(parse_line, lines) if ev]


@dataclass
class Vitals:
    temp_c: Optional[float] = None
    cpu_pct: Optional[float] = None
    load1: Optional[float] = None
    mem_avail_pct: Optional[float] = None
    disk_used_pct: Optional[float] = None
    undervoltage: bool = False
    procs: int = 0
    uptime_s: float = 0.0
    battery: Optional[int] = None
    charging: bool = False
    new_programs: int = 0           # programs she started in a terminal that are still running


class VitalsReader:
    """Reads the Pi's health from /proc, /sys and vcgencmd. root="/" except in tests."""

    def __init__(self, uid: Optional[int] = None, root: str = "/", disk_path: str = "/"):
        self.root = Path(root)
        self.uid = uid
        self.disk_path = disk_path
        self._cpu_prev: Optional[Tuple[int, int]] = None
        self._programs_seen: set = set()         # 'pid:starttime' of programs already counted
        self._first_scan = True

    def _read(self, rel: str) -> str:
        try:
            return (self.root / rel).read_text()
        except OSError:
            return ""

    def temp(self) -> Optional[float]:
        raw = self._read("sys/class/thermal/thermal_zone0/temp").strip()
        return int(raw) / 1000 if raw.isdigit() else None

    def cpu(self) -> Optional[float]:
        """CPU use since the last call, in percent."""
        first = self._read("proc/stat").splitlines()[:1]
        if not first:
            return None
        nums = [int(x) for x in first[0].split()[1:]]
        idle, total = nums[3] + (nums[4] if len(nums) > 4 else 0), sum(nums)
        prev, self._cpu_prev = self._cpu_prev, (idle, total)
        if not prev or total == prev[1]:
            return None
        return round(100 * (1 - (idle - prev[0]) / (total - prev[1])), 1)

    def load(self) -> Optional[float]:
        raw = self._read("proc/loadavg").split()
        return float(raw[0]) if raw else None

    def memory(self) -> Optional[float]:
        info = {}
        for line in self._read("proc/meminfo").splitlines():
            key, _, rest = line.partition(":")
            if rest.split():
                info[key] = int(rest.split()[0])
        if "MemTotal" in info and "MemAvailable" in info:
            return round(100 * info["MemAvailable"] / info["MemTotal"], 1)
        return None

    def disk(self) -> Optional[float]:
        try:
            u = shutil.disk_usage(self.disk_path)
            return round(100 * u.used / u.total, 1)
        except OSError:
            return None

    def undervoltage(self) -> bool:
        """`vcgencmd get_throttled` -> throttled=0x50005. Bit 0 = under-voltage right now."""
        try:
            out = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True,
                                 text=True, timeout=2).stdout
            return bool(int(out.strip().split("=")[1], 16) & 0x1)
        except (OSError, ValueError, IndexError, subprocess.SubprocessError):
            return False

    def uptime(self) -> float:
        raw = self._read("proc/uptime").split()
        return float(raw[0]) if raw else 0.0

    def processes(self) -> Tuple[int, int]:
        """(how many processes exist, how many NEW long-running ones she started in a terminal)."""
        pids = self._pids()
        new = 0
        if self.uid is not None:
            uptime, seen_now = self.uptime(), set()
            for pid in pids:
                key = self._long_running_terminal_program(pid, uptime)
                if key is None:
                    continue
                if key not in self._programs_seen and not self._first_scan:
                    new += 1
                seen_now.add(key)
            self._programs_seen = seen_now       # forget programs that have ended
        self._first_scan = False                 # what ran before the screen started doesn't count
        return len(pids), new

    def _pids(self) -> List[str]:
        try:
            return [p.name for p in (self.root / "proc").iterdir() if p.name.isdigit()]
        except OSError:
            return []

    def _long_running_terminal_program(self, pid: str, uptime: float) -> Optional[str]:
        """'pid:starttime' if this is her program, started from a terminal (not a shell),
        running for at least a minute. Otherwise None.

        /proc/<pid>/stat: "pid (name) state ppid pgrp session tty_nr ... starttime(22nd)"
        """
        proc = self.root / "proc" / pid
        try:
            if proc.stat().st_uid != self.uid:
                return None
            stat = (proc / "stat").read_text()
            name = stat[stat.find("(") + 1: stat.rfind(")")]
            fields = stat[stat.rfind(")") + 2:].split()
            tty, started = int(fields[4]), int(fields[19])
        except (OSError, ValueError, IndexError):
            return None                          # it ended while we looked, or isn't readable
        if tty == 0 or name in SHELLS or uptime - started / CLOCK_TICKS < 60:
            return None
        return f"{pid}:{started}"

    def read(self, battery=None) -> Vitals:
        """Everything at once, for the screen."""
        procs, new = self.processes()
        return Vitals(temp_c=self.temp(), cpu_pct=self.cpu(), load1=self.load(),
                      mem_avail_pct=self.memory(), disk_used_pct=self.disk(),
                      undervoltage=self.undervoltage(), procs=procs, uptime_s=self.uptime(),
                      battery=battery.percent if battery else None,
                      charging=bool(battery and battery.plugged), new_programs=new)
