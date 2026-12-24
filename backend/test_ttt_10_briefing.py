import unittest
import ttt_10_briefing as B


class BriefingTest(unittest.TestCase):
    def test_stale(self):
        self.assertFalse(B.stale("2026-12-19", "2026-12-22", 5))
        self.assertTrue(B.stale("2026-12-10", "2026-12-22", 5))
        self.assertTrue(B.stale(None, "2026-12-22", 5))
        self.assertIn("STALE", B.tag("2026-11-01", "2026-12-22", "fred"))
        self.assertNotIn("STALE", B.tag("2026-12-21", "2026-12-22", "fred"))

    def test_audit_flags_mismatch_and_errors(self):
        rows = B.audit([("a", 1.0, lambda: 1.0), ("b", 2.0, lambda: 2.5), ("c", 3.0, lambda: 1 / 0)])
        self.assertEqual([r[3] for r in rows], [True, False, False])
        self.assertTrue(str(rows[2][2]).startswith("error"))


if __name__ == "__main__":
    unittest.main()
