import sys
import types
import unittest
import numpy as np
import pandas as pd
from engine import indicators as ind
from engine.config import Stock

sys.modules.setdefault("ib_async", types.SimpleNamespace(IB=0, ComboLeg=0, Contract=0, LimitOrder=0, Option=0, Stock=0, util=0))   # not needed offline
from engine.live.wheel_live import call_signal


class WheelLiveTest(unittest.TestCase):
    def test_call_signal_matches_engine_down_intra(self):
        rng, idx = np.random.default_rng(0), pd.bdate_range("2022-01-03", periods=600)
        spy = pd.Series(400 * np.exp(np.cumsum(rng.normal(0, 0.01, 600))), idx)
        c = pd.Series(300 * np.exp(np.cumsum(rng.normal(0, 0.015, 600))), idx)
        bars = pd.DataFrame({"open": c * (1 + rng.normal(0, 0.005, 600)), "close": c})
        x = ind.independent(c, spy, Stock())
        want = (c < ind.ema(c, 50)) & (x.isortino < 0) & (c < bars.open)
        pd.testing.assert_series_equal(call_signal(bars, spy), want, check_names=False)
        self.assertTrue(10 < want.sum() < 590)


if __name__ == "__main__":
    unittest.main()
