"""Regression cases (engineering line): duplicate ETF picks, execution timing, financing, partial periods.
Offline: fake marks only. Run in the backend container: python -m unittest test_ttt_regressions."""
import unittest

import numpy as np
import pandas as pd

import ttt_common as C
from forward_score import score, entry_day


def book(picks, exposure=1, date="2026-11-27", rec="2026-11-27T19:00:00Z"):
    return dict(date=date, recorded_at=rec, exposure=exposure, picks=picks)


def marks(t, d):                                  # every name +10% from 2026-11-30 on; SPY flat
    if t == "SPY":
        return 100
    return 100 if d <= "2026-11-30" else 110


class DuplicatePicks(unittest.TestCase):
    def test_same_etf_twice_equals_one_pick_with_summed_weight(self):
        def m(t, d):
            return 100 if d <= "2026-11-30" else {"XLK": 120, "XLE": 90, "SPY": 100}[t]
        twice = book([dict(ticker="XLK", weight=1), dict(ticker="XLK", weight=1), dict(ticker="XLE", weight=2)])
        once = book([dict(ticker="XLK", weight=2), dict(ticker="XLE", weight=2)])
        self.assertAlmostEqual(score([twice], m, "2026-12-01")["total"], score([once], m, "2026-12-01")["total"])
        self.assertAlmostEqual(score([twice], m, "2026-12-01")["total"], 0.05)


class ExecutionTiming(unittest.TestCase):
    def test_after_close_record_enters_next_session(self):
        self.assertEqual(entry_day(book([], rec="2026-11-27T21:30:00Z")), "2026-11-30")   # 16:30 ET Fri -> Mon
        self.assertEqual(entry_day(book([], rec="2026-11-27T16:00:00Z")), "2026-11-27")   # 11:00 ET, half day closes 13:00

    def test_event_book_enters_the_close_after_the_signal(self):
        idx = pd.bdate_range("2026-01-05", periods=10)
        ret = pd.DataFrame({"A": [0.0] * 10}, idx); ret.iloc[3, 0] = 0.5; ret.iloc[4, 0] = 0.1
        P = dict(ret=ret, cf=ret, ew=pd.Series(0.0, idx))
        ev = pd.DataFrame(dict(i=[2], t=["A"]))                 # signal known at close of row 2
        r, _, _ = C.book(P, ev, 1, start=idx[0])
        self.assertEqual(r.iloc[3], 0.0)                         # the row-3 return (close 2 -> 3) is not captured
        self.assertAlmostEqual(r.iloc[4], 0.1)                   # bought at close 3, held one session


class Financing(unittest.TestCase):
    def test_cash_earns_zero_and_no_leverage(self):
        b = [dict(ticker="A", weight=1)]
        self.assertAlmostEqual(score([book(b, 0.5)], marks, "2026-12-01")["total"], 0.05)
        with self.assertRaises(ValueError):
            score([book(b, 1.5)], marks, "2026-12-01")
        with self.assertRaises(ValueError):
            score([book([dict(ticker="A", weight=-1)])], marks, "2026-12-01")


class PartialPeriods(unittest.TestCase):
    def test_open_month_is_flagged(self):
        out = score([book([dict(ticker="A", weight=1)])], marks, "2026-12-08")
        self.assertTrue(out["months"][-1]["open"])

    def test_month_ends_drop_nothing_but_metrics_see_only_given_days(self):
        idx = pd.bdate_range("2026-10-01", "2026-12-10")
        P = dict(close=pd.DataFrame({"A": np.ones(len(idx))}, idx))
        me = C.month_ends(P, start="2026-10-01")
        self.assertEqual(pd.Timestamp(me[-1]), idx[-1])          # last row is a partial month end: callers must cut at END
        self.assertTrue(all(pd.Timestamp(x) <= pd.Timestamp("2026-11-30") for x in me[:-1]))


if __name__ == "__main__":
    unittest.main()
