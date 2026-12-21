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


class NearTest(unittest.TestCase):
    def test_monthly_five_dollar_strikes(self):                          # ch.strikes has $1 steps; the monthly lists $5 only
        import datetime as dt
        from types import SimpleNamespace as N
        ib = N(reqSecDefOptParams=lambda *a: [N(exchange="SMART", tradingClass="QQQ", expirations=["20261224", "20270115"],
                                                strikes=list(range(640, 671)))])
        opt, O.opt = O.opt, lambda ib_, right, k, exp: (k, exp) if k % 5 == 0 or exp != "20270115" else None
        try:
            self.assertEqual(O.near(ib, N(conId=1), "P", 653, 30, dt.date(2026, 12, 18)), (655, "20270115"))
            self.assertEqual(O.near(ib, N(conId=1), "P", 653, 7, dt.date(2026, 12, 18)), (653, "20261224"))
        finally:
            O.opt = opt


if __name__ == "__main__":
    unittest.main()
