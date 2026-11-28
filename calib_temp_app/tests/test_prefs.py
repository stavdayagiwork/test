import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.prefs import Prefs  # noqa: E402


class PrefsTests(unittest.TestCase):
    def setUp(self):
        self.p = os.path.join(tempfile.mkdtemp(), "ui_prefs.json")

    def test_hide_persists_across_restart(self):
        Prefs(self.p).hide("L1", "2026-11-20T10:00:00+02:00")
        self.assertTrue(Prefs(self.p).is_hidden("L1", "2026-11-20T10:00:00+02:00"))
        self.assertFalse(Prefs(self.p).is_hidden("L2", "2026-11-20T10:00:00+02:00"))

    def test_reappears_after_recalibration_and_forgets_hide(self):
        Prefs(self.p).hide("L1", "2026-11-20T10:00:00+02:00")
        pr = Prefs(self.p)
        self.assertFalse(pr.is_hidden("L1", "2026-11-28T09:00:00+02:00"))   # new run
        # the hide is forgotten, so even the old time no longer hides it
        self.assertFalse(Prefs(self.p).is_hidden("L1", "2026-11-20T10:00:00+02:00"))

    def test_unhide(self):
        pr = Prefs(self.p)
        pr.hide("L1", None)
        self.assertTrue(pr.is_hidden("L1", None))
        pr.unhide("L1")
        self.assertFalse(Prefs(self.p).is_hidden("L1", None))

    def test_corrupt_file_starts_empty(self):
        with open(self.p, "w") as f:
            f.write("{not json")
        self.assertEqual(Prefs(self.p).hidden, {})


if __name__ == "__main__":
    unittest.main()
