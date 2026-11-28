import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models import CalibrationDef, CalibrationEvent, CalibrationRecord, TemperatureSample  # noqa: E402
from app.scanner import Scanner, nearest  # noqa: E402
from app.sources.base import EventSource, SourceError, TemperatureHistorySource  # noqa: E402
from app.store import RecordStore  # noqa: E402

TZ = timezone(timedelta(hours=2))
T0 = datetime(2026, 11, 26, 14, 32, 8, tzinfo=TZ)


def rec(cal="A", ch="Master", t=T0, v=57.0):
    return CalibrationRecord(cal, ch, t.isoformat(timespec="seconds"), v, t.isoformat(), 0.0, "src", "tp")


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.p = os.path.join(tempfile.mkdtemp(), "s.jsonl")

    def test_add_is_idempotent_and_persistent(self):
        s = RecordStore(self.p)
        self.assertTrue(s.add(rec()))
        self.assertFalse(s.add(rec(v=99.0)))
        s2 = RecordStore(self.p)
        self.assertEqual(len(s2.all()), 1)
        self.assertEqual(s2.all()[0].temp_c, 57.0)

    def test_truncated_last_line_is_skipped_and_append_recovers(self):
        s = RecordStore(self.p)
        s.add(rec())
        with open(self.p, "a", encoding="utf-8") as f:
            f.write('{"calibration": "B", "chan')
        s2 = RecordStore(self.p)
        self.assertEqual(s2.corrupt_lines, 1)
        self.assertTrue(s2.add(rec(cal="C")))
        self.assertEqual(sorted(r.calibration for r in RecordStore(self.p).all()), ["A", "C"])

    def test_latest_uses_time_not_insert_order(self):
        s = RecordStore(self.p)
        s.add(rec(t=T0, v=1.0))
        s.add(rec(t=T0 - timedelta(days=3), v=2.0))
        self.assertEqual(s.latest("A", "Master").temp_c, 1.0)

    def test_unknown_fields_tolerated(self):
        d = rec().to_dict(); d["future_field"] = 1
        with open(self.p, "w", encoding="utf-8") as f:
            f.write(json.dumps(d) + "\n")
        self.assertEqual(len(RecordStore(self.p).all()), 1)


class NearestTests(unittest.TestCase):
    def test_picks_closest_within_window_and_channel(self):
        ss = [TemperatureSample("Master", T0 + timedelta(seconds=s), float(s)) for s in (-20, -4, 6, 25)]
        ss.append(TemperatureSample("Slave", T0, 99.0))
        self.assertEqual(nearest(ss, "Master", T0, 30).value_c, -4.0)
        self.assertIsNone(nearest(ss, "Master", T0, 3))
        self.assertIsNone(nearest(ss, "Other", T0, 30))


CAL = CalibrationDef(key="M/CTS/x4.9/MicronToRow", label="x4.9 · MicronToRow", camera="CTS",
                     channels=("Master", "Slave"), path="p")


class FakeEvents(EventSource):
    def __init__(self, t, fail=False):
        self.t, self.fail = t, fail

    def discover(self):
        if self.fail:
            raise SourceError("down")
        return [CAL]

    def last_event(self, cal):
        return CalibrationEvent(cal.key, self.t, "file://x") if self.t else None


class FakeTemps(TemperatureHistorySource):
    def __init__(self, available_until, channels=("Master", "Slave")):
        self.until, self.channels = available_until, channels

    def samples(self, start, end):
        out, t = [], start
        while t <= min(end, self.until):
            out += [TemperatureSample(ch, t, 57.0 if ch == "Master" else 55.0) for ch in self.channels]
            t += timedelta(seconds=10)
        return out


CFG = {"match_window_s": 30, "give_up_after_h": 24}


class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.store = RecordStore(os.path.join(tempfile.mkdtemp(), "s.jsonl"))

    def test_stores_each_channel_once_with_snapshot(self):
        sc = Scanner(CFG, self.store, FakeEvents(T0), FakeTemps(T0 + timedelta(hours=1)))
        self.assertEqual(sc.scan_once(), 2)
        self.assertEqual(sc.scan_once(), 0)
        self.assertEqual(self.store.latest(CAL.key, "Master").temp_c, 57.0)
        self.assertEqual(self.store.latest(CAL.key, "Slave").temp_c, 55.0)
        self.assertEqual(self.store.latest(CAL.key, "Slave").all_channels_c, {"Master": 57.0, "Slave": 55.0})

    def test_missing_channel_stays_pending_other_is_stored(self):
        sc = Scanner(CFG, self.store, FakeEvents(T0), FakeTemps(T0 + timedelta(hours=1), channels=("Master",)))
        self.assertEqual(sc.scan_once(), 1)
        self.assertIn((CAL.key, "Slave"), sc.snapshot()["pending"])

    def test_pending_until_log_catches_up(self):
        now_ev = datetime.now().astimezone()
        temps = FakeTemps(now_ev - timedelta(minutes=5))
        sc = Scanner(CFG, self.store, FakeEvents(now_ev), temps)
        self.assertEqual(sc.scan_once(), 0)
        self.assertIn("waiting", sc.snapshot()["pending"][(CAL.key, "Master")].reason)
        temps.until = now_ev + timedelta(minutes=5)
        self.assertEqual(sc.scan_once(), 2)
        self.assertEqual(sc.snapshot()["pending"], {})

    def test_gives_up_on_old_event_without_samples(self):
        sc = Scanner(CFG, self.store, FakeEvents(T0 - timedelta(days=5)), FakeTemps(T0 - timedelta(days=10)))
        sc.scan_once()
        self.assertIn("gave up", sc.snapshot()["pending"][(CAL.key, "Master")].reason)

    def test_discovery_error_reported_and_last_defs_kept(self):
        ev = FakeEvents(T0)
        sc = Scanner(CFG, self.store, ev, FakeTemps(T0 + timedelta(hours=1)))
        sc.scan_once()
        ev.fail = True
        sc.scan_once()
        snap = sc.snapshot()
        self.assertIn("calibrations", snap["errors"])
        self.assertEqual(len(snap["defs"]), 1)

    def test_stored_value_survives_source_loss(self):
        Scanner(CFG, self.store, FakeEvents(T0), FakeTemps(T0 + timedelta(hours=1))).scan_once()
        sc = Scanner(CFG, self.store, FakeEvents(None), FakeTemps(T0 - timedelta(days=99)))
        sc.scan_once()
        self.assertEqual(self.store.latest(CAL.key, "Master").temp_c, 57.0)


if __name__ == "__main__":
    unittest.main()
