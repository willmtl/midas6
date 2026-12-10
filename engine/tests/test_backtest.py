import unittest
import pandas as pd
from engine.backtest import pick
from engine.config import Costs


def surf(spread=0.05):
    K = [90.0, 95.0, 100.0, 105.0]
    rows = [dict(dte=d, strike=k, right="P", bid=b, ask=b + spread, spot=100.0, iv=0.3, delta=-de)
            for d in (7, 28) for k, b, de in zip(K, [0.5, 1.2, 3.0, 6.0], [0.10, 0.22, 0.48, 0.75])]
    return pd.DataFrame(rows)


class PickTest(unittest.TestCase):
    def test_delta_mode_picks_nearest_delta_in_nearest_expiry(self):
        row = pick(surf(), 0.25, 30, (0.18, 0.32), Costs())
        self.assertEqual((row.dte, row.strike), (28, 95.0))

    def test_no_expiry_near_target_or_illiquid(self):
        self.assertIsNone(pick(surf(), 0.25, 90, (0.18, 0.32), Costs()))           # nearest expiry 62 days off
        self.assertIsNone(pick(surf(spread=1.0), 0.25, 30, (0.18, 0.32), Costs()))  # spread filter

    def test_pct_and_expected_move_modes(self):
        self.assertEqual(pick(surf(), 0, 30, (0, 1), Costs(), "pct", 0.05).strike, 95.0)
        # EM: ATM IV 0.3 * sqrt(28/365) = 8.3% -> 1 SD below 100 is ~91.7 -> nearest listed 90
        self.assertEqual(pick(surf().assign(T=28 / 365), 0, 30, (0, 1), Costs(), "em", 1.0).strike, 90.0)




class TestRenames(unittest.TestCase):
    def test_meta_before_rename_is_fb(self):
        from engine.data import _segments
        self.assertEqual(_segments("META", "2021-01-01", "2021-12-31"), [("FB", "2021-01-01", "2021-12-31")])
        self.assertEqual(_segments("META", "2022-06-01", "2022-06-30"),
                         [("FB", "2022-06-01", "2022-06-08"), ("META", "2022-06-09", "2022-06-30")])
        self.assertEqual(_segments("META", "2023-01-01", "2023-01-31"), [("META", "2023-01-01", "2023-01-31")])
        self.assertEqual(_segments("SPY", "2021-01-01", "2021-01-31"), [("SPY", "2021-01-01", "2021-01-31")])


if __name__ == "__main__":
    unittest.main()
