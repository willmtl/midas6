import datetime as dt
import math
import unittest
import numpy as np
import pandas as pd
from engine import vol, indicators as ind
from engine.config import Earnings, Stock
from engine.events import EventRisk, report_sessions, OBSERVE, NO_NEW, REVERSAL_ONLY, EXPIRE_BEFORE, NORMAL


class VolTest(unittest.TestCase):
    def test_bs_put_call_parity_and_iv_roundtrip(self):
        S, K, T, r = 100.0, np.array([90, 100, 110.0]), 30 / 365, 0.04
        c, p = vol.bs_price(S, K, T, 0.3, "C", r), vol.bs_price(S, K, T, 0.3, "P", r)
        np.testing.assert_allclose(c - p, S - K * math.exp(-r * T), atol=1e-6)
        np.testing.assert_allclose(vol.implied_vol(p, S, K, T, "P", r), 0.3, atol=1e-4)

    def test_iv_nan_below_intrinsic(self):
        self.assertTrue(np.isnan(vol.implied_vol(5.0, 100, 110, 0.1, "P")))

    def test_expected_move_matches_spec_table(self):
        self.assertAlmostEqual(276 * (1 - vol.expected_move(0.40, 30 / 365)), 244.35, places=2)

    def test_zscore_uses_only_past_sessions(self):
        days = pd.date_range("2024-01-01", periods=30).date
        df = pd.DataFrame({"session": days, "slot": 0, "right": "P", "dbucket": 2, "tbucket": 3,
                           "iv": [0.20 + 0.01 * (i % 2) for i in range(29)] + [0.30]})
        z = vol.iv_zscore(df, lookback_sessions=20, min_samples=10, smooth=0)
        self.assertTrue(np.isnan(z.iloc[5]))                              # < min_samples
        self.assertGreater(z.iloc[-1], 10)                                # spike vs past only
        df.loc[29, "iv"] = 0.205
        self.assertLess(abs(vol.iv_zscore(df, smooth=0).iloc[-1]), 0.5)


class IndicatorTest(unittest.TestCase):
    def test_beta_is_lagged_and_correct(self):
        rng = np.random.default_rng(0)
        rm = pd.Series(rng.normal(0, 0.01, 300))
        r = 1.5 * rm + pd.Series(rng.normal(0, 0.002, 300))
        b = ind.rolling_beta(r, rm, 60)
        self.assertTrue(not np.isnan(b.iloc[60]) and abs(b.iloc[-1] - 1.5) < 0.1)
        self.assertTrue(np.isnan(b.iloc[59]))                             # first estimate only after 60 past bars

    def test_independent_flat_when_stock_is_pure_beta(self):
        rng = np.random.default_rng(1)
        spy = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, 300))))
        stock = 100 * (1 + 2 * spy.pct_change().fillna(0)).cumprod()
        out = ind.independent(stock, spy, Stock())
        self.assertLess(out.resid.iloc[100:].abs().max(), 1e-3)

    def test_regime_precedence(self):
        up = pd.Series(np.linspace(100, 200, 300))
        self.assertEqual(ind.market_regime(up).iloc[-1], "strong_bull")
        crash = pd.concat([up, pd.Series(np.linspace(200, 150, 20))], ignore_index=True)
        self.assertEqual(ind.market_regime(crash).iloc[-1], "bear")       # below 200 but EMA50 still above
        long_bear = pd.concat([crash, pd.Series(np.linspace(120, 80, 200))], ignore_index=True)
        self.assertEqual(ind.market_regime(long_bear).iloc[-1], "strong_bear")


class EarningsTest(unittest.TestCase):
    def setUp(self):
        self.sessions = list(pd.bdate_range("2024-01-01", periods=60).date)

    def test_after_close_report_maps_to_next_session(self):
        d = self.sessions[30]
        self.assertEqual(report_sessions([(d, "AfterMarket")], self.sessions), [31])
        self.assertEqual(report_sessions([(d, "BeforeMarket")], self.sessions), [30])
        self.assertEqual(report_sessions([(d, None)], self.sessions), [31])

    def test_phases_and_spanning(self):
        er = EventRisk(self.sessions, [30], Earnings())
        self.assertEqual([er.phase(i) for i in (10, 22, 27, 30, 31, 32, 34)],
                         [NORMAL, EXPIRE_BEFORE, NO_NEW, OBSERVE, OBSERVE, REVERSAL_ONLY, NORMAL])
        self.assertTrue(er.allows(22, "sell_put", expiry_session=28))     # expires before the report
        self.assertFalse(er.allows(22, "sell_put", expiry_session=30))    # spans it
        self.assertFalse(er.allows(5, "sell_call", expiry_session=40))    # far away but still spans
        self.assertTrue(er.allows(32, "buy_stock") and not er.allows(32, "sell_put", 40))


class ReviewFixTest(unittest.TestCase):
    def test_rsi_without_losses_is_100(self):
        self.assertEqual(ind.rsi(pd.Series(np.arange(1.0, 60.0))).iloc[-1], 100.0)

    def test_missing_or_unknown_timing_counts_as_after_close(self):
        s = [dt.date(2024, 1, d) for d in (2, 3, 4, 5)]
        for when in (np.nan, None, "amc"):
            self.assertEqual(report_sessions([("2024-01-03", when)], s), [2])
        self.assertEqual(report_sessions([("2024-01-03", "BeforeMarket")], s), [1])

    def test_zscore_window_counts_sessions_not_rows(self):
        rng = np.random.default_rng(0)
        rows = [dict(session=i, slot="10:00", right="P", dbucket=k, tbucket=1, iv=0.2 + 0.01 * rng.standard_normal())
                for i in range(200) for k in (1, 2) if k == 1 or i < 20 or i == 190]
        df = pd.DataFrame(rows)
        z = vol.iv_zscore(df, 20, 10, smooth=0)
        stale = (df.dbucket == 2) & (df.session == 190)
        self.assertTrue(z[stale].isna().all())                  # its last 20 sessions hold no observations
        self.assertTrue(z[(df.dbucket == 1) & (df.session == 190)].notna().all())


if __name__ == "__main__":
    unittest.main()
