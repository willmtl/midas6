"""rsi2_live.signal matches the backtest rule (long_only_streams2.mr): enter RSI(2) < 10 above SMA200, exit close > SMA5."""
import pathlib
import sys
import types
import unittest

import numpy as np
import pandas as pd

sys.modules.setdefault("ib_async", types.SimpleNamespace(IB=0, ComboLeg=0, Contract=0, LimitOrder=0, Option=0, Stock=0, util=0))
sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "live"))
import rsi2_live as R


def backtest_on(x):
    d = x.diff(); u = d.clip(lower=0).ewm(alpha=.5).mean(); v = (-d).clip(lower=0).ewm(alpha=.5).mean(); rsi = 100 - 100 / (1 + u / v)
    ent, ex, on, out = (rsi < 10) & (x > x.rolling(200).mean()), x > x.rolling(5).mean(), False, []
    for i in range(len(x)):
        on = (on and not ex.iloc[i]) or (not on and ent.iloc[i]); out.append(on)
    return out


class SignalTest(unittest.TestCase):
    def test_matches_backtest_path(self):
        x = pd.Series(100 * np.exp(np.cumsum(np.random.default_rng(1).normal(0.0005, 0.012, 900))))
        want, on = backtest_on(x), False
        for i in range(200, len(x)):
            s = R.signal(x.iloc[:i + 1].reset_index(drop=True), on)
            on = (on and s != "sell") or (not on and s == "buy")
            self.assertEqual(on, want[i], i)
        self.assertGreater(sum(want), 20)

    def test_no_buy_without_200_days(self):
        self.assertIsNone(R.signal(pd.Series(np.linspace(100, 90, 150)), False))


if __name__ == "__main__":
    unittest.main()
