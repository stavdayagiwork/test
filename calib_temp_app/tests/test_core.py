import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models import CalibrationEvent, CalibrationRecord, TemperatureSample  # noqa: E402
from app.scanner import Scanner, nearest  # noqa: E402
from app.sources.base import EventSource, SourceError, TemperatureHistorySource  # noqa: E402
from app.store import RecordStore  # noqa: E402

TZ = timezone(timedelta(hours=2))
T0 = datetime(2026, 11, 26, 14, 32, 8, tzinfo=TZ)


def rec(cal="A", ch="CH1", t=T0, v=23.4):
    return CalibrationRecord(cal, ch, t.isoformat(timespec="seconds"), v, t.isoformat(), 0.0, "src", "tp")


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.p = os.path.join(self.d, "s.jsonl")

    def test_add_is_idempotent_and_persistent(self):
        s = RecordStore(self.p)
        self.assertTrue(s.add(rec()))
        self.assertFalse(s.add(rec(v=99.0)))          # same key, ignored
        s2 = RecordStore(self.p)
        self.assertEqual(len(s2.all()), 1)
        self.assertEqual(s2.all()[0].temp_c, 23.4)

    def test_truncated_last_line_is_skipped_and_append_recovers(self):
        s = RecordStore(self.p)
        s.add(rec())
        with open(self.p, "a", encoding="utf-8") as f:
            f.write('{"calibration": "B", "chan')         # simulated crash mid-write
        s2 = RecordStore(self.p)
        self.assertEqual(s2.corrupt_lines, 1)
        self.assertTrue(s2.add(rec(cal="C")))
        s3 = RecordStore(self.p)
        self.assertEqual(sorted(r.calibration for r in s3.all()), ["A", "C"])

    def test_latest_uses_time_not_insert_order(self):
        s = RecordStore(self.p)
        s.add(rec(t=T0, v=1.0))
        s.add(rec(t=T0 - timedelta(days=3), v=2.0))
        self.assertEqual(s.latest("A", "CH1").temp_c, 1.0)

    def test_unknown_fields_tolerated(self):
        d = rec().to_dict(); d["future_field"] = 1
        with open(self.p, "w", encoding="utf-8") as f:
            f.write(json.dumps(d) + "\n")
        self.assertEqual(len(RecordStore(self.p).all()), 1)


class NearestTests(unittest.TestCase):
    def test_picks_closest_within_window_and_channel(self):
        ss = [TemperatureSample("CH1", T0 + timedelta(seconds=s), float(s)) for s in (-20, -4, 6, 25)]
        ss.append(TemperatureSample("CH2", T0, 99.0))
        self.assertEqual(nearest(ss, "CH1", T0, 30).value_c, -4.0)
        self.assertIsNone(nearest(ss, "CH1", T0, 3))
        self.assertIsNone(nearest(ss, "CH9", T0, 30))


class FakeEvents(EventSource):
    def __init__(self, t, fail=False):
        self.t, self.fail = t, fail

    def last_event(self, calibration):
        if self.fail:
            raise SourceError("down")
        return CalibrationEvent(calibration, self.t, "log://x") if self.t else None


class FakeTemps(TemperatureHistorySource):
    def __init__(self, available_until):
        self.until = available_until

    def samples(self, start, end):
        out, t = [], start
        while t <= min(end, self.until):
            out += [TemperatureSample("CH1", t, 23.0), TemperatureSample("CH2", t, 24.0)]
            t += timedelta(seconds=10)
        return out


CFG = {"match_window_s": 30, "give_up_after_h": 24,
       "calibrations": [{"name": "A", "camera": "CAM 1", "temp_channel": "CH1"}]}


class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.store = RecordStore(os.path.join(tempfile.mkdtemp(), "s.jsonl"))

    def test_stores_once_with_snapshot(self):
        sc = Scanner(CFG, self.store, FakeEvents(T0), FakeTemps(T0 + timedelta(hours=1)))
        self.assertEqual(sc.scan_once(), 1)
        self.assertEqual(sc.scan_once(), 0)
        r = self.store.all()[0]
        self.assertEqual(r.temp_c, 23.0)
        self.assertEqual(r.all_channels_c, {"CH1": 23.0, "CH2": 24.0})
        self.assertLessEqual(abs(r.sample_offset_s), 30)

    def test_pending_until_temperature_pc_catches_up(self):
        temps = FakeTemps(T0 - timedelta(minutes=5))          # PC lagging
        now_ev = datetime.now().astimezone()
        sc = Scanner(CFG, self.store, FakeEvents(now_ev), temps)
        self.assertEqual(sc.scan_once(), 0)
        self.assertIn("waiting", sc.snapshot()["pending"]["A"].reason)
        temps.until = now_ev + timedelta(minutes=5)
        self.assertEqual(sc.scan_once(), 1)
        self.assertEqual(sc.snapshot()["pending"], {})

    def test_gives_up_on_old_event_without_samples(self):
        sc = Scanner(CFG, self.store, FakeEvents(T0 - timedelta(days=5)), FakeTemps(T0 - timedelta(days=10)))
        sc.scan_once()
        self.assertIn("gave up", sc.snapshot()["pending"]["A"].reason)

    def test_source_error_reported_not_raised(self):
        sc = Scanner(CFG, self.store, FakeEvents(T0, fail=True), FakeTemps(T0))
        sc.scan_once()
        self.assertIn("events", sc.snapshot()["errors"])

    def test_stored_value_survives_source_loss(self):
        Scanner(CFG, self.store, FakeEvents(T0), FakeTemps(T0 + timedelta(hours=1))).scan_once()
        # Source logs gone: event source finds nothing, temp PC has nothing.
        sc = Scanner(CFG, self.store, FakeEvents(None), FakeTemps(T0 - timedelta(days=99)))
        sc.scan_once()
        self.assertEqual(self.store.latest("A", "CH1").temp_c, 23.0)


if __name__ == "__main__":
    unittest.main()
