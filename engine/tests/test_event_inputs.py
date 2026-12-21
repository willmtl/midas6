"""Event and volatility input edge cases. No market service required."""
import unittest

import numpy as np
import pandas as pd

from engine import events, vol
from engine.config import Earnings


class EventInputTest(unittest.TestCase):
    def test_old_reports_do_not_create_first_session_event(self):
        sessions = [pd.Timestamp(d).date() for d in ("2026-12-18", "2026-12-21")]
        self.assertEqual(events.report_sessions([("2020-02-01", "BeforeMarket")], sessions), [])
        self.assertEqual(events.report_sessions([("2026-12-18", "AfterMarket")], sessions), [1])

    def test_boundary_on_long_weekend(self):
        for year in (2001, 2026):
            sessions = [pd.Timestamp(f"{year}-01-02") + pd.offsets.Week(weekday=0)]
            monday = sessions[0].date()
            friday = monday - pd.Timedelta(days=3)
            self.assertEqual(events.report_sessions([(friday, "AMC")], [monday]), [0])
            self.assertEqual(events.report_sessions([(friday, "BMO")], [monday]), [])
        monday = pd.Timestamp("2026-12-28").date()
        self.assertEqual(events.report_sessions([("2026-12-24", "AMC")], [monday]), [0])
        self.assertEqual(events.report_sessions([("2026-12-24", "BMO")], [monday]), [])

    def test_missing_reactions_do_not_erase_observed_tail(self):
        closes = [100, 50, 100, 100, 100, 100, 100, 100, 100, np.nan]
        risk = events.EventRisk(list(range(10)), [1, 3, 5, 7, 9], Earnings(), closes)
        self.assertAlmostEqual(risk.shock(9), .425)
        self.assertTrue(np.isnan(risk.move_stats(5)[0]))

    def test_invalid_price_pair_excluded(self):
        risk = events.EventRisk([0, 1, 2], [1, 2], Earnings(), [100, 0, 90])
        self.assertEqual(risk.moves, {})

    def move(self, quotes, spot=100):
        day = pd.Timestamp("2026-12-14")
        g = pd.DataFrame(quotes, columns=["strike", "right", "bid", "ask"])
        g["expiration"] = day + pd.Timedelta(days=4)
        return events.implied_event_move(g, spot, day, day + pd.Timedelta(days=1), 0)

    def test_nearest_complete_straddle(self):
        rows = [(100, "C", 2, 2), (101, "C", 1, 1), (101, "P", 2, 2)]
        self.assertAlmostEqual(self.move(rows)[0], .03)
        self.assertTrue(np.isnan(self.move(rows)[1]))

    def test_crossed_quote_excluded(self):
        self.assertTrue(np.isnan(self.move([(100, "C", 4, 2), (100, "P", 2, 2)])[0]))

    def test_straddle_tie_independent_of_file_order(self):
        rows = [(99, "C", 2, 2), (99, "P", 1, 1), (101, "C", 2, 2), (101, "P", 3, 3)]
        self.assertEqual(self.move(rows)[0], self.move(rows[::-1])[0])


class VolInputTest(unittest.TestCase):
    def test_invalid_tree_price_has_no_delta(self):
        iv, delta = vol.tree_iv_delta([-1.], 100, 100, .1, "P")
        self.assertTrue(np.isnan(iv[0]) and np.isnan(delta[0]))

    def test_tree_scalar_and_grid(self):
        price, delta = vol.tree_price_delta(100., 100., .1, .25, "C")
        grid, dg = vol.tree_price_delta(100., [[100., 105.], [95., 100.]], .1, .25, "C")
        self.assertEqual(grid.shape, (2, 2))
        self.assertAlmostEqual(float(price), grid[0, 0])
        self.assertAlmostEqual(float(delta), dg[1, 1])

    def test_time_zone_equivalence(self):
        times = pd.Series(pd.to_datetime(["2026-12-18 19:00Z", "2026-12-18 20:00Z"]))
        result = vol.year_frac(times, "2026-12-18")
        np.testing.assert_allclose(result * vol.YEAR_SECONDS, [7200, 3600])

    def test_tree_roundtrip(self):
        prices, deltas = vol.tree_price_delta(100., [95., 100., 105.], .1, .32, "P", .03)
        iv, actual = vol.tree_iv_delta(prices, 100., [95., 100., 105.], .1, "P", .03)
        np.testing.assert_allclose(iv, .32, atol=1e-6)
        np.testing.assert_allclose(actual, deltas, atol=1e-6)

    def test_year_fraction_index(self):
        idx = pd.date_range("2026-12-18 14:00", periods=2, freq="h", tz="America/New_York")
        result = vol.year_frac(idx, "2026-12-18")
        np.testing.assert_allclose(result * vol.YEAR_SECONDS, [7200, 3600])

    def test_year_fraction_naive_local(self):
        self.assertEqual(vol.year_frac(pd.Timestamp("2026-12-18 15:00"), "2026-12-18") * vol.YEAR_SECONDS, 3600)

    def test_smoothing_uses_prior_slot_without_crossing_session_boundary(self):
        data = pd.DataFrame(dict(session=[1, 1, 2, 2, 3, 3, 3], slot=[0, 1, 0, 1, 0, 0, 1],
                                 iv=[.2, .2, .3, .3, .4, .5, .3], right="P", dbucket=0, tbucket=0))
        raw = vol.iv_zscore(data, 2, 2, smooth=0)
        smooth = vol.iv_zscore(data, 2, 2, smooth=3)
        self.assertAlmostEqual(smooth.iloc[-1], .5 * raw.iloc[-1] + .5 * raw.iloc[-3:-1].mean())
        self.assertTrue(smooth.iloc[:4].isna().all())

    def test_smoothing_does_not_depend_on_same_slot_row_order(self):
        data = pd.DataFrame(dict(session=[1, 2, 3, 3, 3], slot=[0, 0, 0, 0, 1],
                                 iv=[.2, .3, .4, .5, .4], right="P", dbucket=0, tbucket=0))
        def result(frame):
            return vol.iv_zscore(frame, 2, 2, smooth=3).sort_index()
        pd.testing.assert_series_equal(result(data), result(data.iloc[[0, 1, 3, 2, 4]]))
