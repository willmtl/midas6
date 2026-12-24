"""Offline regression cases for the frozen portfolio and daily trace."""
import unittest
import pandas as pd
from forward_score import score, entry_day, completed_day, missing_months
from flagship_checks import basket_risk, signature


def book(weights=(1, 1), exposure=1):
    return dict(date="2026-11-27", recorded_at="2026-11-27T19:00:00Z", exposure=exposure,
                picks=[dict(ticker=t, weight=w) for t, w in zip("AB", weights)])


def price(name, day):
    return 100 if day == "2026-11-30" else 110


class ForwardTest(unittest.TestCase):
    def test_monthly_gaps(self):
        now = pd.Timestamp("2027-01-04T17:00Z")
        self.assertEqual(missing_months([book()], now), ["2026-12"])
        with self.assertRaises(ValueError):
            missing_months([book(), book()], now)

    def test_weights(self):
        for weights in [(1, 1), (4, 1), (0.5, 0.5)]:
            for exp in (0, 0.5, 1):
                self.assertEqual(score([book(weights, exp)], price, "2026-12-01")["total"], 0.1 * exp)
        def unequal(t, d):
            return 100 if t == "B" else price(t, d)
        self.assertEqual(score([book((4, 1))], unequal, "2026-12-01")["total"], 0.08)
        self.assertEqual(score([book(())], price, "2026-12-01")["total"], 0)

    def test_audit_example_and_scale(self):
        def marks(t, d):                       # A +10%, B -5%
            return 100 if d == "2026-11-30" else (110 if t == "A" else 95)
        for weights in [(4, 1), (8, 2), (0.4, 0.1)]:
            self.assertAlmostEqual(score([book(weights, 0.5)], marks, "2026-12-01")["total"], 0.035)

    def test_tsx_holiday_mark(self):
        b = dict(date="2024-06-28", recorded_at="2024-06-28T16:00:00Z", exposure=1,
                 picks=[dict(ticker="CS.TO", weight=1)])
        def marks(t, d):                       # TSX shut 2024-07-01 (Canada Day); NYSE open
            return {"2024-06-28": 100, "2024-07-02": 120}.get(d) if t == "CS.TO" else 100
        result = score([b], marks, "2024-07-01")
        self.assertEqual(result["total"], 0)
        self.assertFalse(result["months"][0]["provisional"])

    def test_late_freeze_and_early_close(self):
        self.assertEqual(entry_day(book()), "2026-11-30")
        self.assertEqual(completed_day(pd.Timestamp("2026-11-27T17:00Z")), "2026-11-25")
        self.assertEqual(completed_day(pd.Timestamp("2026-11-27T19:00Z")), "2026-11-27")
        self.assertIsNone(score([book()], price, "2026-11-30")["total"])

    def test_compounding(self):
        second = dict(book((1, 0)), date="2026-12-31", recorded_at="2026-12-31T17:00Z")
        def marks(t, d):
            if d == "2027-01-04":
                return 55
            return price(t, d)
        result = score([book(), second], marks, "2027-01-04")
        self.assertEqual(result["total"], -0.45)
        self.assertEqual(result["spy_total"], -0.45)
        self.assertEqual([r["open"] for r in result["months"]], [False, True])

    def test_incomplete_marks(self):
        for missing in ("A", "SPY"):
            result = score([book()], lambda t, d: None if t == missing else price(t, d), "2026-12-01")
            self.assertIsNone(result["total" if missing == "A" else "spy_total"])
            self.assertTrue(result["months"][0]["provisional"])
        self.assertEqual(score([book((1, 0))], lambda t, d: None if t == "B" else price(t, d),
                               "2026-12-01")["total"], 0.1)

    def test_invalid_books(self):
        for books in ([book(), book()], [book((-1, 1))], [book((0, 0))]):
            with self.assertRaises(ValueError):
                score(books, price, "2026-12-01")

    def test_reconciliation(self):
        self.assertNotEqual(signature(book()), signature(book(exposure=.5)))
        self.assertNotEqual(signature(book()), signature(book((4, 1))))

    def test_synchronized_risk(self):
        days = pd.date_range("2026-11-02", periods=3)
        data = {t: pd.DataFrame({"Close": x}, index=days)
                for t, x in zip("AB", ([100, 80, 120], [100, 120, 80]))}
        def risk():
            return basket_risk(book(), data, {}, days, *days[[0, -1]])
        self.assertEqual(risk(), (0, 0))
        data["A"]["Close"] = [100, 120, 120]
        self.assertEqual(risk()[0], 0)
        self.assertAlmostEqual(risk()[1], 1 / 1.2 - 1)
        dropped = dict(book(), picks=book()["picks"] + [dict(ticker="C", weight=None)])
        self.assertEqual(basket_risk(dropped, data, {}, days, *days[[0, -1]]), risk())
        del data["A"]
        self.assertEqual(risk(), (None, None))


if __name__ == "__main__":
    unittest.main()
