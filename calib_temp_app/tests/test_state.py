import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.config import load_config  # noqa: E402
from app.scanner import LivePoller, Scanner  # noqa: E402
from app.sources import build_sources  # noqa: E402
from app.state import build_state, history  # noqa: E402
from app.store import RecordStore  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class StateTests(unittest.TestCase):
    def test_mock_pipeline_view_model(self):
        cfg = load_config(os.path.join(HERE, "config.mock.json"))
        cfg["store_path"] = os.path.join(tempfile.mkdtemp(), "s.jsonl")
        store = RecordStore(cfg["store_path"])
        ev, th, lv = build_sources(cfg)
        sc, live = Scanner(cfg, store, ev, th), LivePoller(lv)
        sc.scan_once()
        live.poll_once()
        st = build_state(cfg, store, sc, live)
        self.assertEqual(len(st["items"]), 8)
        self.assertEqual(sorted({i["group"] for i in st["items"]}), ["2D", "CTS"])
        for it in st["items"]:
            expected = ["Master", "Slave"] if it["group"] == "CTS" else []
            self.assertEqual([c["channel"] for c in it["channels"]], expected)
            if it["group"] == "2D":
                self.assertEqual(it["status"], "no_temp_source")
            self.assertIn(it["status"], {"in_band", "out_band", "pending", "stale_live", "no_live", "never_run", "no_temp_source"})
            for c in it["channels"]:
                if c["record"] and c["live_c"] is not None:
                    self.assertAlmostEqual(c["delta_c"], c["live_c"] - c["record"]["temp_c"])
        h = history(store, st["items"][0]["key"])
        self.assertTrue(all(r["calibration"] == st["items"][0]["key"] for r in h))

    def test_real_config_without_machine_reports_errors(self):
        cfg = load_config(os.path.join(HERE, "config.example.json"))
        cfg["store_path"] = os.path.join(tempfile.mkdtemp(), "s.jsonl")
        cfg["sources"]["calibrations"]["root"] = "/nonexistent/Falcon"
        cfg["sources"]["temperature"]["dir"] = "/nonexistent/errorlog"
        store = RecordStore(cfg["store_path"])
        ev, th, lv = build_sources(cfg)
        sc, live = Scanner(cfg, store, ev, th), LivePoller(lv)
        sc.scan_once()
        live.poll_once()
        st = build_state(cfg, store, sc, live)
        self.assertEqual(st["items"], [])
        self.assertIn("calibrations", st["errors"])
        self.assertIn("live", st["errors"])


if __name__ == "__main__":
    unittest.main()
