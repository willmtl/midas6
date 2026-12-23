"""Core-engine sweep: total-return benchmark, settled-only yfinance caches."""
import sys
import types
import unittest
from unittest import mock

import numpy as np
import pandas as pd

from engine import metrics, themes


class TotalReturnTest(unittest.TestCase):
    def test_dividend_reinvested_on_ex_date(self):
        ix = pd.bdate_range("2024-03-11", periods=3)
        px = pd.Series([100.0, 101.0, 101.0], ix)
        tr = metrics.total_return(px, px, {ix[2]: 1.01})
        self.assertAlmostEqual(tr.iloc[2], 102.01)         # flat price on the ex-date + 1% dividend: 101 * 1.01

    def test_hold_is_not_alpha_against_total_return(self):
        ix = pd.bdate_range("2021-01-04", periods=750)
        rng = np.random.default_rng(1)
        adj = pd.Series(100 * np.cumprod(1 + rng.normal(4e-4, 0.01, len(ix))), ix)
        divs = {d: 0.004 * adj[d] for d in ix[::63]}       # ~1.6%/yr cash dividends
        held = metrics.total_return(adj, adj, divs)       # a buy-and-hold paid its dividends
        self.assertAlmostEqual(metrics.stats(held, held)["alpha"], 0.0, places=9)
        self.assertGreater(metrics.stats(held, adj)["alpha"], 0.01)   # the price-only bench booked them as alpha

    def test_no_dividends_is_the_price_index(self):
        ix = pd.bdate_range("2024-03-11", periods=3)
        px = pd.Series([100.0, 90.0, 99.0], ix)
        pd.testing.assert_series_equal(metrics.total_return(px, px, {}), px)


class YfinanceSettledTest(unittest.TestCase):
    def test_today_row_is_not_cached(self):
        today = pd.Timestamp.now("America/New_York").normalize().tz_localize(None)
        ix = pd.DatetimeIndex([today - pd.Timedelta(days=2), today - pd.Timedelta(days=1), today])
        yf = types.SimpleNamespace(download=lambda *a, **k: pd.DataFrame({"Close": [1.0, 2.0, 3.0]}, ix))
        with mock.patch.dict(sys.modules, {"yfinance": yf}):
            x = themes._yf("^GSPC", start="2024-01-01")
        self.assertEqual(list(x["Close"]), [1.0, 2.0])


if __name__ == "__main__":
    unittest.main()
