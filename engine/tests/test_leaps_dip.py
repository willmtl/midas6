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
