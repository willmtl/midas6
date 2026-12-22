"""Stale marks vs confirmed delistings, and recovery sensitivity (forward_marks.py)."""
import unittest
import forward_marks as M


def book(picks=("A", "B")):
    return dict(date="2026-11-27", recorded_at="2026-11-27T19:00:00Z", exposure=1,
                picks=[dict(ticker=t, weight=1) for t in picks])


# entry = 2026-11-30 close (recorded after the 11-27 close); A +10%; B has no close on the end day
CLOSES = {("A", "2026-11-30"): 100, ("A", "2026-12-15"): 110, ("B", "2026-11-30"): 50, ("B", "2026-12-10"): 40,
          ("SPY", "2026-11-30"): 600, ("SPY", "2026-12-15"): 606}


def close_on(t, d):
    return CLOSES.get((t, d))


def last_close(t, d):
    k = sorted(x for (tt, x) in CLOSES if tt == t and x < d)
    return (k[-1], CLOSES[(t, k[-1])]) if k else None


class MarksTest(unittest.TestCase):
    def test_classify(self):
        none = lambda t: None
        self.assertEqual(M.classify("A", "2026-12-15", close_on, last_close, none)["status"], "ok")
        self.assertEqual(M.classify("B", "2026-12-15", close_on, last_close, none)["status"], "stale")      # 5 days
        self.assertEqual(M.classify("B", "2026-12-31", close_on, last_close, none)["status"], "missing")    # 21 days
        self.assertEqual(M.classify("B", "2026-12-31", close_on, last_close, lambda t: "2026-12-11")["status"], "delisted")
        self.assertEqual(M.classify("B", "2026-12-31", close_on, last_close, lambda t: "2027-01-05")["status"], "missing")

    def test_audit_rows_only_for_bad_marks(self):
        out, rows = M.audit([book()], close_on, last_close, lambda t: None, "2026-12-15")
        self.assertIsNone(out["total"])                          # forward_score refuses to compound
        self.assertEqual([(r["ticker"], r["side"], r["status"]) for r in rows], [("B", "end", "stale")])

    def test_sensitivity_brackets(self):
        s = M.sensitivity([book()], close_on, last_close, "2026-12-15")
        # A +10% at half weight; B at recovery r of its last close 40 vs entry 50
        self.assertAlmostEqual(s[0.0]["total"], 0.5 * 0.10 + 0.5 * -1.0)
        self.assertAlmostEqual(s[0.5]["total"], 0.5 * 0.10 + 0.5 * -0.6)
        self.assertAlmostEqual(s[1.0]["total"], 0.5 * 0.10 + 0.5 * -0.2)
        self.assertEqual(s[1.0]["provisional"], 0)


if __name__ == "__main__":
    unittest.main()
