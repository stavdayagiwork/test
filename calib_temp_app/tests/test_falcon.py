import os
import sys
import tempfile
import time
import unittest
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.sources.base import SourceError  # noqa: E402
from app.sources.falcon import (CalibFileEventSource, CtsLogHistory, CtsLogLive, CtsLogReader,  # noqa: E402
                                parse_line)

SAMPLE = "2026-11-17 13:07:27,315 [02272:   25] INFO  CtsGrabberCLI::Radient(Slave )::Info(0) - DeviceTemperature: 57"


def L(ts, ch, v, ms="000"):
    return f"{ts},{ms} [02272:   25] INFO  CtsGrabberCLI::Radient({ch} )::Info(0) - DeviceTemperature: {v}\n"


class ParseTests(unittest.TestCase):
    def test_user_sample_line(self):
        s = parse_line(SAMPLE)
        self.assertEqual(s.channel, "Slave")
        self.assertEqual(s.value_c, 57.0)
        self.assertEqual(s.time.replace(tzinfo=None), datetime(2026, 11, 17, 13, 7, 27, 315000))

    def test_master_and_case_insensitive(self):
        s = parse_line("2026-11-17 13:07:28,001 [1] INFO X::Radient(Master)::Info(0) - devicetemperature: 58")
        self.assertEqual((s.channel, s.value_c), ("Master", 58.0))

    def test_ignores_other_lines(self):
        self.assertIsNone(parse_line("2026-11-17 13:07:27,315 [02272:   25] INFO  CtsGrabberCLI::Radient(Slave )::Info(0) - FrameRate: 120"))
        self.assertIsNone(parse_line("garbage DeviceTemperature: 5"))


class LogTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.reader = CtsLogReader({"dir": self.dir, "tail_bytes": 4096})

    def write(self, d, lines, enc="utf-8"):
        with open(self.reader.path_for(d), "w", encoding=enc, newline="\r\n") as f:
            f.writelines(lines)

    def test_filename_pattern(self):
        self.assertTrue(self.reader.path_for(date(2026, 11, 17)).endswith("CtsGrabServer_2026_11_17.net"))

    def test_history_crosses_midnight(self):
        self.write(date(2026, 11, 17), [L("2026-11-17 23:59:50", "Master", 57)])
        self.write(date(2026, 11, 18), [L("2026-11-18 00:00:10", "Master", 58)])
        h = CtsLogHistory(self.reader)
        tz = datetime.now().astimezone().tzinfo
        t = datetime(2026, 11, 18, 0, 0, 0, tzinfo=tz)
        vals = sorted(s.value_c for s in h.samples(t - timedelta(seconds=30), t + timedelta(seconds=30)))
        self.assertEqual(vals, [57.0, 58.0])

    def test_utf16_log(self):
        self.write(date(2026, 11, 17), [L("2026-11-17 13:00:00", "Slave", 56)], enc="utf-16")
        self.assertEqual(self.reader.day(date(2026, 11, 17))[0].value_c, 56.0)

    def test_cache_refreshes_when_file_grows(self):
        d = date(2026, 11, 17)
        self.write(d, [L("2026-11-17 13:00:00", "Slave", 56)])
        self.assertEqual(len(self.reader.day(d)), 1)
        time.sleep(0.01)
        with open(self.reader.path_for(d), "a", encoding="utf-8") as f:
            f.write(L("2026-11-17 13:01:00", "Slave", 57))
        self.assertEqual(len(self.reader.day(d)), 2)

    def test_live_takes_latest_per_channel_from_tail(self):
        today = datetime.now().date()
        ts = today.strftime("%Y-%m-%d")
        filler = ["2026-01-01 00:00:00,000 noise line " + "x" * 80 + "\n"] * 200
        self.write(today, filler + [L(ts + " 08:00:00", "Master", 55), L(ts + " 08:00:01", "Slave", 54),
                                    L(ts + " 09:00:00", "Master", 57), L(ts + " 09:00:01", "Slave", 56)])
        cur = CtsLogLive(self.reader).current()
        self.assertEqual((cur["Master"].value_c, cur["Slave"].value_c), (57.0, 56.0))

    def test_missing_dir_is_source_error(self):
        r = CtsLogReader({"dir": os.path.join(self.dir, "nope")})
        with self.assertRaises(SourceError):
            r.day(date(2026, 11, 17))

    def test_missing_day_file_is_empty_not_error(self):
        self.assertEqual(self.reader.day(date(2020, 1, 1)), [])


class ChannelTests(unittest.TestCase):
    def test_channel_from_camera_folder(self):
        from app.sources.falcon import channel_of
        self.assertEqual(channel_of("CTS_GEN_9"), "CTS")
        self.assertEqual(channel_of("2D_Cam"), "2D")
        self.assertEqual(channel_of("ColorVerification"), "Color Verification")
        self.assertEqual(channel_of("IR_GEN_2"), "IR")
        self.assertEqual(channel_of("TDI"), "TDI")
        self.assertEqual(channel_of("CCS_1"), "CCS")
        self.assertEqual(channel_of("Weird"), "Weird")

    def test_all_cameras_discovered_temp_only_for_cts(self):
        os.environ["COMPUTERNAME"] = "M1"
        root = tempfile.mkdtemp()
        for cam, rel in (("CTS_GEN_9", ("MicronToRow", "Local_Um2RowPair.csv")), ("IR_GEN_2", ("MicronToRow", "Local_Um2RowPair.csv"))):
            d = os.path.join(root, "M1", "Cameras", cam, "Calibration", "x4.9", rel[0])
            os.makedirs(d)
            open(os.path.join(d, rel[1]), "w").close()
        # old config with camera fixed to CTS_GEN_9 must not hide other channels
        src = CalibFileEventSource({"root": root, "camera": "CTS_GEN_9"}, {"CTS": ["Master", "Slave"]})
        defs = src.discover()
        self.assertEqual([(d.group, d.channels) for d in defs], [("CTS", ("Master", "Slave")), ("IR", ())])


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self._env = os.environ.get("COMPUTERNAME")
        os.environ["COMPUTERNAME"] = "HAWK_109143"   # Windows reports upper case

    def tearDown(self):
        if self._env is None:
            os.environ.pop("COMPUTERNAME", None)
        else:
            os.environ["COMPUTERNAME"] = self._env

    def test_uses_computer_name_folder_case_insensitive_and_ignores_others(self):
        root = tempfile.mkdtemp()
        for m in ("Hawk_109143", "Hawk_000001"):
            d = os.path.join(root, m, "Cameras", "CTS_GEN_9", "Calibration", "x4.9", "MicronToRow")
            os.makedirs(d)
            open(os.path.join(d, "Local_Um2RowPair.csv"), "w").close()
        src = CalibFileEventSource({"root": root, "camera": "CTS_GEN_9", "machine": "auto"}, ["Master"])
        defs = src.discover()
        self.assertEqual({d.machine for d in defs}, {"Hawk_109143"})
        self.assertEqual(src.machine, "auto")

    def test_old_config_star_means_computer_name(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "Hawk_109143"))
        os.makedirs(os.path.join(root, "Other"))
        src = CalibFileEventSource({"root": root, "machine": "*"}, ["Master"])
        self.assertEqual(src.resolve_machine(), "Hawk_109143")

    def test_no_folder_for_computer_is_clear_error(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "Hawk_000001"))
        src = CalibFileEventSource({"root": root}, ["Master"])
        with self.assertRaises(SourceError) as cm:
            src.discover()
        self.assertIn("HAWK_109143", str(cm.exception))
        self.assertIn("Hawk_000001", str(cm.exception))

    def test_explicit_machine_overrides(self):
        src = CalibFileEventSource({"root": "/x", "machine": "Hawk_5"}, ["Master"])
        self.assertEqual(src.resolve_machine(), "Hawk_5")

    def test_finds_lenses_and_uses_mtime(self):
        root = tempfile.mkdtemp()
        paths = {}
        for lens in ("x4.9", "x10", "x2.5"):
            d = os.path.join(root, "Hawk_109143", "Cameras", "CTS_GEN_9", "Calibration", lens, "MicronToRow")
            os.makedirs(d)
            p = os.path.join(d, "Local_Um2RowPair.csv")
            open(p, "w").close()
            paths[lens] = p
        # a lens folder without the calibration file must be ignored
        os.makedirs(os.path.join(root, "Hawk_109143", "Cameras", "CTS_GEN_9", "Calibration", "x50", "MicronToRow"))
        t = datetime(2026, 11, 17, 13, 7, 30).timestamp()
        os.utime(paths["x4.9"], (t, t))

        src = CalibFileEventSource({"root": root, "camera": "CTS_GEN_9",
                                    "files": [{"name": "MicronToRow", "relative": "MicronToRow\\Local_Um2RowPair.csv"}]},
                                   ["Master", "Slave"])
        defs = src.discover()
        self.assertEqual([d.lens for d in defs], ["x2.5", "x4.9", "x10"])
        d49 = defs[1]
        self.assertEqual(d49.machine, "Hawk_109143")
        self.assertEqual(d49.key, "Hawk_109143/CTS_GEN_9/x4.9/MicronToRow")
        ev = src.last_event(d49)
        self.assertEqual(ev.time.replace(tzinfo=None), datetime(2026, 11, 17, 13, 7, 30))

    def test_two_families_grouped_per_lens(self):
        root = tempfile.mkdtemp()
        base = os.path.join(root, "Hawk_109143", "Cameras", "CTS_GEN_9", "Calibration")
        for lens in ("x4.9", "x10"):
            os.makedirs(os.path.join(base, lens, "MicronToRow"))
            open(os.path.join(base, lens, "MicronToRow", "Local_Um2RowPair.csv"), "w").close()
        os.makedirs(os.path.join(base, "x4.9", "CameraMatching"))
        open(os.path.join(base, "x4.9", "CameraMatching", "CameraMatching_Master.csv"), "w").close()
        src = CalibFileEventSource({"root": root, "camera": "CTS_GEN_9", "files": [
            {"name": "MicronToRow", "relative": "MicronToRow\\Local_Um2RowPair.csv"},
            {"name": "Line Deformation", "relative": "CameraMatching\\CameraMatching_Master.csv"}]}, ["Master", "Slave"])
        defs = src.discover()
        self.assertEqual(sorted((d.kind, d.lens) for d in defs),
                         [("Line Deformation", "x4.9"), ("MicronToRow", "x10"), ("MicronToRow", "x4.9")])
        ld = next(d for d in defs if d.kind == "Line Deformation")
        self.assertEqual(ld.key, "Hawk_109143/CTS_GEN_9/x4.9/Line Deformation")
        self.assertTrue(ld.path.endswith("CameraMatching_Master.csv"))

    def test_builtin_families_merge_with_old_config(self):
        from app.sources.falcon import merged_families
        old_cfg = {"files": [{"name": "MicronToRow", "relative": "MicronToRow\\Local_Um2RowPair.csv"}]}
        self.assertEqual([f["name"] for f in merged_families(old_cfg)],
                         ["MicronToRow", "Line Deformation", "Intensity Matching"])
        only = {"use_builtin_families": False, "files": [{"name": "X", "relative": "a\\b.csv"}]}
        self.assertEqual([f["name"] for f in merged_families(only)], ["X"])

    def test_file_directly_in_lens_folder(self):
        root = tempfile.mkdtemp()
        lens_dir = os.path.join(root, "Hawk_109143", "Cameras", "CTS_GEN_9", "Calibration", "x4.9")
        os.makedirs(lens_dir)
        open(os.path.join(lens_dir, "GainOffset_Master.bin"), "wb").close()
        src = CalibFileEventSource({"root": root, "camera": "CTS_GEN_9"}, ["Master", "Slave"])
        defs = [d for d in src.discover() if d.kind == "Intensity Matching"]
        self.assertEqual(len(defs), 1)
        d = defs[0]
        self.assertEqual((d.machine, d.camera, d.lens), ("Hawk_109143", "CTS_GEN_9", "x4.9"))
        self.assertTrue(d.path.endswith("GainOffset_Master.bin"))

    def test_missing_root_is_source_error(self):
        src = CalibFileEventSource({"root": "/nonexistent/x"}, ["Master"])
        with self.assertRaises(SourceError):
            src.discover()


if __name__ == "__main__":
    unittest.main()
