"""Synthetic sessions for the intraday put-timing study. No provider calls."""
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from engine.config import Config
from engine.experiments import iv_timing as study

D = pd.Timestamp("2026-01-05")
PREV = pd.Timestamp("2026-01-02")
EXP = pd.Timestamp("2026-02-02")


def sample(exp=EXP, slots=("10:00",), path=((1., 2.),), settled=100., every=1):
    dates = pd.DatetimeIndex([PREV, D, exp])
    bars = pd.DataFrame(dict(close=[100., 100., settled], adj_close=[100., 100., settled]), index=dates)
    chain = pd.DataFrame([dict(date=PREV, expiration=exp, right="P", strike=95., bid=1., ask=1.1)] +
                         [dict(date=D + pd.Timedelta(days=i+1), expiration=exp, right="P",
                               strike=95., bid=b, ask=a) for i, (b, a) in enumerate(path)])
    series = pd.DataFrame(dict(strike=95., bid=1., ask=1.1, iv=.25, ad=.25, S=100.,
                               vwap=100., T=.08), index=list(slots)) if slots else None
    with patch.object(study.data, "bars", return_value=bars), patch.object(
            study.data, "chain_eod", side_effect=lambda tk, year: chain[chain.date.dt.year == year]), patch.object(
            study, "slot_series", return_value=series):
        return study.run_ticker("X", D, D, every, Config(), {})


class TimingTest(unittest.TestCase):
    def test_no_data_range(self):
        with patch.object(study.data, "bars", return_value=pd.DataFrame(index=pd.DatetimeIndex([]))):
            trades = study.run_ticker("X", D, D, 1, Config(), {})
        self.assertTrue(trades.empty)
        self.assertTrue((study.summarize(trades).samples == 0).all())

    def test_missing_reclaim(self):
        s = pd.DataFrame({"S": [99, 100, 101], "vwap": [100, np.nan, 100]},
                         index=["10:00", "10:05", "10:10"])
        self.assertEqual(study.choose("directional", s, {}, np.nan), "10:10")

    def test_missing_chain_does_not_disappear(self):
        tr = sample(slots=())
        self.assertEqual(len(tr), len(study.RULES))
        self.assertTrue((tr.status == "no_slots").all())
        summary = study.summarize(tr)
        self.assertEqual(summary.loc["fixed_1000", "unavailable"], 1)
        self.assertTrue(np.isnan(summary.loc["fixed_1000", "missed"]))

    def test_wrong_expiry_rejected(self):
        tr = sample(exp=D + pd.Timedelta(days=90))
        self.assertFalse(tr.traded.any())
        self.assertTrue((tr.status == "no_target_expiry").all())

    def test_new_year_uses_previous_close(self):
        with patch(__name__ + ".PREV", pd.Timestamp("2025-12-31")):
            tr = sample()
        self.assertTrue(tr.loc[tr.rule == "fixed_1000", "traded"].item())

    def test_all_missed_summary(self):
        tr = sample(slots=("10:05",))
        summary = study.summarize(tr)
        self.assertEqual(summary.loc["directional", "missed"], 1)
        self.assertEqual(summary.loc["fixed_1000", "unavailable"], 1)
        self.assertTrue(np.isnan(summary.loc["fixed_1000", "win"]))

    def test_invalid_settlement(self):
        tr = sample(settled=np.nan)
        self.assertTrue((tr.status == "invalid_settlement").all())

    def test_bad_asks_do_not_create_gains(self):
        tr = sample(path=((2., 1.), (0., 0.), (1., np.inf)))
        row = tr[tr.rule == "fixed_1000"].iloc[0]
        self.assertTrue(np.isnan(row.mfe_bp) and np.isnan(row.mae_bp))

    def test_net_assignment_and_pairing(self):
        tr = sample(slots=("10:00", "15:45"), settled=90.)
        row = tr[tr.rule == "fixed_1000"].iloc[0]
        self.assertAlmostEqual(row.pnl_bp, (1 - .0065 - 5) / 95 * 10000)
        self.assertTrue(row.assigned)
        summary = study.summarize(tr)
        self.assertEqual(summary.loc["fixed_1545", "pairs"], 1)
        self.assertEqual(summary.loc["fixed_1545", "d_pnl_vs_1000"], 0)

    def test_negative_sampling_stride_rejected(self):
        with self.assertRaisesRegex(ValueError, "every"):
            sample(every=-1)
