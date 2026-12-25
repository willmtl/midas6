import unittest
import pandas as pd
from engine.experiments.atm_paper import stop_net


class StopNetTest(unittest.TestCase):
    def test_stop_hit_and_hold(self):
        ix = pd.bdate_range("2026-01-05", periods=25)
        up = pd.DataFrame({"adj_open": 10.0, "adj_close": [10.0, 10.5, 11.2, 9.0] + [9.0] * 21}, index=ix)
        net, h, done = stop_net(up, 0)
        self.assertEqual((h, done), (2, True))   # +12% at the third close: covered there, extra cost
        self.assertAlmostEqual(net, -.12 - .0025)
        down = up.assign(adj_close=9.0)
        net, h, done = stop_net(down, 36)   # 36%/yr fee
        self.assertEqual((h, done), (20, True))
        self.assertAlmostEqual(net, .1 - .36 * ((ix[20] - ix[0]).days + 1) / 360)
        self.assertFalse(stop_net(down.iloc[:5], 0)[2])
