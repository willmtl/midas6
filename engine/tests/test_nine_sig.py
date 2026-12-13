import unittest
import pandas as pd
from engine.experiments.nine_sig import nine_sig


class NineSigTest(unittest.TestCase):
    def setUp(self):
        self.idx = pd.to_datetime(["2020-03-31", "2020-06-30", "2020-07-01"])
        self.bond = pd.Series(1.0, self.idx)

    def test_excess_over_9pct_sold_into_bonds(self):
        _, t = nine_sig(pd.Series([1.0, 1.2, 1.2], self.idx), self.bond, stick=False)
        self.assertAlmostEqual(t.trade[0], -(0.72 - 0.654))
        self.assertAlmostEqual(t.tqqq[0], 0.654)

    def test_shortfall_bought_only_up_to_bond_balance(self):
        _, t = nine_sig(pd.Series([1.0, 0.1, 0.1], self.idx), self.bond, stick=False, cap=None)
        self.assertAlmostEqual(t.trade[0], 0.4)
        self.assertAlmostEqual(t["agg"][0], 0)
