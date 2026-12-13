import unittest
from unittest import mock
import pandas as pd

with mock.patch("engine.data.fred", return_value=pd.Series(dtype=float)), \
        mock.patch("json.load", return_value={}), mock.patch("builtins.open"):
    from engine.experiments import leaps_dip as L


class PortfolioTest(unittest.TestCase):
    def test_short_put_marked_then_settled(self):
        L.rate = pd.Series([0.0], index=[pd.Timestamp("2000-01-01")])
        d = list(pd.bdate_range("2024-01-01", periods=4))
        t = dict(entry=d[0], exit=d[2], strike=100.0, credit=10.0, marks=pd.Series([10.0, 4, 0], index=d[:3]))
        e = L.portfolio([t], 1, d)
        self.assertEqual(t["n"], 100)                                 # 1e6 / (100 * 100) contracts, cash-secured
        self.assertEqual(list(e), [1e6, 1.06e6, 1.1e6, 1.1e6])


class LongPortfolioTest(unittest.TestCase):
    def test_call_sized_to_share_exposure(self):
        from engine.experiments import leaps_buy as B
        L.rate = pd.Series([0.0], index=[pd.Timestamp("2000-01-01")])
        d = list(pd.bdate_range("2024-01-01", periods=3))
        t = dict(entry=d[0], exit=d[1], spot=100.0, cost=20.0, val=pd.Series([19.0, 30], index=d[:2]))
        e = B.portfolio_long([t], 1, d, 1)
        self.assertEqual(t["n"], 100)                                 # 1e6 of share exposure at spot 100
        self.assertEqual(list(e), [1e6 - 1e4, 1.1e6, 1.1e6])          # bought at the ask, marked/sold at the bid

    def test_premium_fraction(self):
        from engine.experiments import leaps_buy as B
        L.rate = pd.Series([0.0], index=[pd.Timestamp("2000-01-01")])
        d = list(pd.bdate_range("2024-01-01", periods=2))
        t = dict(entry=d[0], exit=d[1], spot=100.0, cost=20.0, val=pd.Series([20.0, 40], index=d))
        e = B.portfolio_long([t], 3, d, float("inf"), 0.3)
        self.assertEqual(t["n"], 150)                                 # 3e5 of premium / 20 / 100
        self.assertEqual(list(e), [1e6, 1.3e6])

    def test_half_tranche_takes_half_a_slot(self):
        from engine.experiments import leaps_buy as B
        L.rate = pd.Series([0.0], index=[pd.Timestamp("2000-01-01")])
        d = list(pd.bdate_range("2024-01-01", periods=2))
        tr = [dict(entry=d[0], exit=d[1], spot=100.0, cost=20.0, w=0.5, val=pd.Series([20.0, 20], index=d)) for _ in range(3)]
        B.portfolio_long(tr, 1, d, 1)
        self.assertEqual([t.get("n") for t in tr], [50, 50, None])   # two halves fill the one slot, the third is skipped

    def test_idle_cash_parked(self):
        from engine.experiments import leaps_buy as B
        d = list(pd.bdate_range("2024-01-01", periods=2))
        e = B.portfolio_long([], 1, d, 1, park=pd.Series([0.0, 0.1], index=d))
        self.assertAlmostEqual(e.iloc[-1], 1.1e6)                     # idle cash earns the parked asset's return
