import unittest
import pandas as pd
from engine.experiments.payout_scan import from_capital


class FromCapitalTest(unittest.TestCase):
    def test_price_held_means_paid_from_gains(self):
        self.assertEqual(from_capital(pd.Series([50.0, 48, 51]), pd.Series([0, 2.0, 2])), 0)

    def test_price_drop_over_payouts(self):
        self.assertAlmostEqual(from_capital(pd.Series([50.0, 45, 40]), pd.Series([0, 5.0, 5])), 1.0)
        self.assertAlmostEqual(from_capital(pd.Series([50.0, 48]), pd.Series([0, 8.0])), 0.25)

    def test_no_payout_is_nan(self):
        self.assertTrue(pd.isna(from_capital(pd.Series([50.0, 40]), pd.Series([0.0, 0]))))
