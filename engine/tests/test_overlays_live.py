"""Overlay A sizing: shares covered min(2 x equity, 15% of equity / width), in whole contracts (backtest kA)."""
import pathlib
import sys
import types
import unittest

sys.modules.setdefault("ib_async", types.SimpleNamespace(IB=0, ComboLeg=0, Contract=0, LimitOrder=0, Option=0, Stock=0, util=0))
sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "live"))
import overlays_live as O


class SizingTest(unittest.TestCase):
    def test_wide_spread_risk_cap(self):
        self.assertEqual(O.a_contracts(400_000, 600, 560, 500), 10)      # 15% / (60/600) = 1.5x equity = 1000 sh
        self.assertEqual(O.a_contracts(400_000, 600, 580, 480), 6)       # 0.9x equity = 600 sh

    def test_narrow_spread_two_x_cap(self):
        self.assertEqual(O.a_contracts(400_000, 600, 560, 550), 13)      # capped at 2 x equity = 1333 sh -> 13


class SpreadBuyDayTest(unittest.TestCase):
    def test_buy_days(self):
        self.assertTrue(O.s_buy_day(True, 600, 590))                      # first session of the month
        self.assertTrue(O.s_buy_day(False, None, 600))                    # first run
        self.assertTrue(O.s_buy_day(False, 600, 618))                     # +3% rally
        self.assertFalse(O.s_buy_day(False, 600, 617.9))


if __name__ == "__main__":
    unittest.main()
