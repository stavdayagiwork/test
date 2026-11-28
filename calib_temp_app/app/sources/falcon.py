"""Real machine sources.

Calibration events
    <root>\\<machine>\\Cameras\\<camera>\\Calibration\\<lens>\\<relative file>
    e.g. C:\\Falcon\\Data\\Machine\\Hawk_109143\\Cameras\\CTS_GEN_9\\Calibration\\x4.9\\MicronToRow\\Local_Um2RowPair.csv
    The calibration time is the file's last-write time (mtime), on the clock of
    the PC running this app.

Camera temperature (history and live)
    ACQ daily log: \\\\10.0.10.1\\c$\\Bis\\errorlog\\CtsGrabServer_YYYY_MM_DD.net
    2026-11-17 13:07:27,315 [02272:   25] INFO  CtsGrabberCLI::Radient(Slave )::Info(0) - DeviceTemperature: 57
    Timestamps are on the ACQ clock and are read as local time of this PC.
"""
from __future__ import annotations

import glob
import logging
import os
import re
import threading
from datetime import date, datetime, timedelta
from typing import Dict, List, Optional, Tuple

from ..models import CalibrationDef, CalibrationEvent, TemperatureSample
from .base import EventSource, LiveCameraSource, SourceError, TemperatureHistorySource

log = logging.getLogger(__name__)

_LINE = re.compile(
    r"^(?P<ts>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})(?:[,.](?P<ms>\d{1,3}))?"
    r".*?\((?P<ch>[A-Za-z]+)\s*\)"
    r".*?DeviceTemperature\s*[:=]\s*(?P<val>-?\d+(?:\.\d+)?)",
    re.IGNORECASE,
)


def _local_tz():
    return datetime.now().astimezone().tzinfo


def parse_line(line: str, tz=None) -> Optional[TemperatureSample]:
    if "emperature" not in line and "EMPERATURE" not in line:   # cheap pre-filter
        return None
    m = _LINE.search(line)
    if not m:
        return None
    t = datetime.strptime(m.group("ts"), "%Y-%m-%d %H:%M:%S")
    if m.group("ms"):
        t = t.replace(microsecond=int(m.group("ms").ljust(3, "0")) * 1000)
    t = t.replace(tzinfo=tz or _local_tz())
    ch = m.group("ch").strip().capitalize()                     # "Slave ", "MASTER" -> "Slave", "Master"
    return TemperatureSample(ch, t, float(m.group("val")))


def _open_text(path: str):
    with open(path, "rb") as f:
        head = f.read(4)
    if head[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return open(path, "r", encoding="utf-16", errors="replace")
    return open(path, "r", encoding="utf-8-sig", errors="replace")


# ---------------------------------------------------------------- events

# Calibration families known to this build, relative to <lens> folder.
# Merged with sources.calibrations.files from config.json (config wins on the
# same name), so a new EXE brings new families without editing config.json.
# Set "use_builtin_families": false in config to use only the config list.
BUILTIN_FAMILIES = [
    {"name": "MicronToRow", "relative": "MicronToRow\\Local_Um2RowPair.csv"},
    {"name": "Line Deformation", "relative": "CameraMatching\\CameraMatching_Master.csv"},
    {"name": "Intensity Matching", "relative": "GainOffset_Master.bin"},
]


def merged_families(cfg: dict) -> List[dict]:
    out = {f["name"]: f for f in (BUILTIN_FAMILIES if cfg.get("use_builtin_families", True) else [])}
    for f in cfg.get("files") or []:
        out[f["name"]] = f
    return list(out.values())

# Machine channels, in display order: (token in camera folder name, display name).
CHANNELS = [("CCS", "CCS"), ("2D", "2D"), ("COLOR", "Color Verification"), ("CTS", "CTS"),
            ("IR", "IR"), ("TDI", "TDI")]
CHANNEL_ORDER = [name for _, name in CHANNELS]


def channel_of(camera_folder: str) -> str:
    """CTS_GEN_9 -> CTS, 2D_Cam -> 2D, ColorVerification -> Color Verification.
    Unknown folders keep their own name."""
    up = camera_folder.upper()
    tokens = re.split(r"[_\-\s.]+", up)
    for key, name in CHANNELS:
        if up.startswith(key) or key in tokens:
            return name
    return camera_folder


class CalibFileEventSource(EventSource):
    name = "calibrations"

    def __init__(self, cfg: dict, temp_channels: Dict[str, List[str]]):
        self.root = cfg["root"]
        self.machine = cfg.get("machine", "auto")
        # All camera folders by default. The old key "camera" is ignored on purpose:
        # configs created before channels existed had it fixed to CTS_GEN_9.
        self.camera = cfg.get("camera_filter", "*")
        self.files = merged_families(cfg)
        if isinstance(temp_channels, (list, tuple)):      # legacy: channels of the CTS log
            temp_channels = {"CTS": list(temp_channels)}
        self.temp_channels = {k: tuple(v) for k, v in temp_channels.items()}
        self.machines_found: List[str] = []

    def resolve_machine(self) -> str:
        """Folder under root for this machine.

        "auto" (default) and "*" mean: the folder named like this computer
        (COMPUTERNAME), matched case-insensitively because Windows reports the
        name in upper case. Any other value is used as given.
        """
        if self.machine not in ("auto", "*", ""):
            return self.machine
        name = computer_name()
        try:
            dirs = [d for d in os.listdir(self.root) if os.path.isdir(os.path.join(self.root, d))]
        except OSError as e:
            raise SourceError(f"cannot list {self.root}: {e}")
        for d in dirs:
            if d.lower() == name.lower():
                return d
        raise SourceError(f"no folder for this computer ({name}) under {self.root}. "
                          f"Found: {', '.join(sorted(dirs)) or 'none'}. "
                          f"Set sources.calibrations.machine in config.json to override.")

    def discover(self) -> List[CalibrationDef]:
        if not os.path.isdir(self.root):
            raise SourceError(f"calibration root not found: {self.root}")
        machine_dir = self.resolve_machine()
        out: List[CalibrationDef] = []
        machines = set()
        for spec in self.files:
            rel = spec["relative"].replace("\\", "/")
            pattern = os.path.join(self.root, glob.escape(machine_dir), "Cameras", self.camera, "Calibration", "*", *rel.split("/"))
            for p in glob.glob(pattern):
                parts = os.path.normpath(p).split(os.sep)
                n_rel = len(rel.split("/"))
                lens = parts[-n_rel - 1]
                camera = parts[-n_rel - 3]
                machine = parts[-n_rel - 5]
                machines.add(machine)
                group = channel_of(camera)
                out.append(CalibrationDef(
                    key=f"{machine}/{camera}/{lens}/{spec['name']}",
                    label=f"{lens} · {spec['name']}",
                    camera=camera, channels=self.temp_channels.get(group, ()), path=p,
                    lens=lens, kind=spec["name"], machine=machine, group=group,
                ))
        self.machines_found = sorted(machines)
        if len(machines) > 1:
            log.warning("several machine folders match: %s", self.machines_found)
        return sorted(out, key=lambda d: (_group_sort(d.group), d.camera, d.kind, _lens_sort(d.lens)))

    def last_event(self, cal: CalibrationDef) -> Optional[CalibrationEvent]:
        try:
            ts = os.path.getmtime(cal.path)
        except FileNotFoundError:
            return None
        except OSError as e:
            raise SourceError(f"cannot read {cal.path}: {e}")
        t = datetime.fromtimestamp(ts).astimezone().replace(microsecond=0)
        return CalibrationEvent(cal.key, t, cal.path)


def computer_name() -> str:
    import socket
    return os.environ.get("COMPUTERNAME") or socket.gethostname().split(".")[0]


def _group_sort(g: str) -> Tuple[int, str]:
    return (CHANNEL_ORDER.index(g) if g in CHANNEL_ORDER else len(CHANNEL_ORDER), g)


def _lens_sort(lens: str) -> Tuple[float, str]:
    m = re.search(r"\d+(?:\.\d+)?", lens)
    return (float(m.group()) if m else 1e9, lens)


# ---------------------------------------------------------------- ACQ log

class CtsLogReader:
    """Reads DeviceTemperature samples from the ACQ daily logs.

    Whole-day parses are cached by (path, size, mtime) so a re-scan does not
    re-read an unchanged file. Live reads only the tail of today's file.
    """

    def __init__(self, cfg: dict):
        self.dir = cfg["dir"]
        self.pattern = cfg.get("file_pattern", "CtsGrabServer_%Y_%m_%d.net")
        self.tail_bytes = int(cfg.get("tail_bytes", 2_000_000))
        self._cache: Dict[str, Tuple[Tuple[int, float], List[TemperatureSample]]] = {}
        self._lock = threading.Lock()

    def path_for(self, d: date) -> str:
        return os.path.join(self.dir, d.strftime(self.pattern))

    def _check_dir(self) -> None:
        if not os.path.isdir(self.dir):
            raise SourceError(f"ACQ log folder not reachable: {self.dir}")

    def day(self, d: date) -> List[TemperatureSample]:
        p = self.path_for(d)
        try:
            st = os.stat(p)
        except FileNotFoundError:
            self._check_dir()
            return []
        except OSError as e:
            raise SourceError(f"cannot access {p}: {e}")
        sig = (st.st_size, st.st_mtime)
        with self._lock:
            hit = self._cache.get(p)
            if hit and hit[0] == sig:
                return hit[1]
        tz = _local_tz()
        out: List[TemperatureSample] = []
        try:
            with _open_text(p) as f:
                for line in f:
                    s = parse_line(line, tz)
                    if s:
                        out.append(s)
        except OSError as e:
            raise SourceError(f"cannot read {p}: {e}")
        with self._lock:
            # keep a few days only
            if len(self._cache) > 4:
                self._cache.pop(next(iter(self._cache)))
            self._cache[p] = (sig, out)
        return out

    def tail_latest(self, d: date) -> Dict[str, TemperatureSample]:
        p = self.path_for(d)
        try:
            size = os.path.getsize(p)
        except FileNotFoundError:
            self._check_dir()
            return {}
        except OSError as e:
            raise SourceError(f"cannot access {p}: {e}")
        tz = _local_tz()
        latest: Dict[str, TemperatureSample] = {}
        try:
            with open(p, "rb") as f:
                f.seek(max(0, size - self.tail_bytes))
                data = f.read()
        except OSError as e:
            raise SourceError(f"cannot read {p}: {e}")
        enc = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8"
        for line in data.decode(enc, errors="replace").splitlines():
            s = parse_line(line, tz)
            if s and (s.channel not in latest or s.time >= latest[s.channel].time):
                latest[s.channel] = s
        return latest


class CtsLogHistory(TemperatureHistorySource):
    name = "ACQ log"

    def __init__(self, reader: CtsLogReader):
        self.reader = reader

    def samples(self, start: datetime, end: datetime) -> List[TemperatureSample]:
        out: List[TemperatureSample] = []
        d = start.date()
        while d <= end.date():
            out.extend(s for s in self.reader.day(d) if start <= s.time <= end)
            d += timedelta(days=1)
        return out


class CtsLogLive(LiveCameraSource):
    name = "ACQ log"

    def __init__(self, reader: CtsLogReader):
        self.reader = reader

    def current(self) -> Dict[str, TemperatureSample]:
        today = datetime.now().date()
        latest = self.reader.tail_latest(today)
        if not latest:  # just after midnight, or today's file not created yet
            latest = self.reader.tail_latest(today - timedelta(days=1))
        return latest
