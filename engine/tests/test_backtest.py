import unittest
import pandas as pd
from types import SimpleNamespace
from engine.backtest import Backtest, Ticker, pick, split_adjusted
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


class StrikeAdjustTest(unittest.TestCase):
    def test_held_contract_marked_from_adjusted_series(self):
        d0, d1, x = pd.Timestamp("2023-12-26"), pd.Timestamp("2023-12-27"), pd.Timestamp("2024-01-19")
        row = lambda d, k, b: dict(date=d, expiration=x, strike=k, right="C", bid=b, ask=round(b + 0.1, 2))
        ch = pd.DataFrame([row(d0, 400.0, 5.0), row(d1, 399.78, 5.2), row(d1, 401.0, 4.6)])
        std, adj = split_adjusted("QQQ", ch)
        self.assertEqual(list(std.strike), [400.0, 401.0])            # adjusted series never offered for new trades
        t = Ticker.__new__(Ticker)
        t.chain = {d: g.reset_index(drop=True) for d, g in std.groupby("date")}
        t.adj = {d: g.reset_index(drop=True) for d, g in adj.groupby("date")}
        self.assertEqual(t.quote(d1, "C", 400.0, x), (5.2, 5.3))      # 400 held from d0 -> its 399.78 series
        self.assertEqual(t.quote(d1, "C", 401.0, x), (4.6, 4.7))
        self.assertIs(split_adjusted("SPY", ch)[0], ch)


class SafePickTest(unittest.TestCase):
    def test_distance_and_support(self):
        s = surf()                                          # strikes 90..105, spot 100
        row = pick(s, 0.25, 30, (0.0, 1.0), Costs(), "safe", 0.03)
        self.assertLessEqual(row.strike, 97.0)
        row = pick(s, 0.25, 30, (0.0, 1.0), Costs(), "safe", 0.03, support=92.0)
        self.assertEqual(row.strike, 90.0)                  # below support when such a strike exists


class RankTest(unittest.TestCase):
    def test_separate_rankings(self):
        d0, d1 = pd.Timestamp("2024-01-02"), pd.Timestamp("2024-01-03")

        def tk(srt, ivz, beta):
            ind = pd.DataFrame(dict(isortino=[0.0, srt], bmom=[0.0, srt], isortino_sig=[0.0, 0.0],
                                    rs_slope=[0.0, 0.0], beta=[beta, beta]), index=[d0, d1])
            return SimpleNamespace(ind=ind, sidx={d0: 0, d1: 1}, iv_z={d1: ivz})
        bt = object.__new__(Backtest)
        bt.t = {"MOM": tk(2.0, -1.0, 2.0), "IV": tk(-1.0, 3.0, 0.5), "FLAT": tk(0.0, float("nan"), 1.0)}
        P = SimpleNamespace(shares={}, covered_shares=lambda tk: 0)
        top, order = bt._rank(P, d1, 1)
        self.assertEqual(top["stock"], {"MOM"})              # best Sortino / momentum
        self.assertEqual(top["put"], {"IV"})                 # high IV z, low beta, missing IV ranks last
        self.assertEqual(set(order), set(bt.t))


class CashNeedTest(unittest.TestCase):
    def test_buys_put_collateral_and_call_buybacks(self):
        bt = Backtest.__new__(Backtest)
        bt.t = {"X": SimpleNamespace(quote=lambda d, r, k, e: (1.0, 1.5))}
        call, put = SimpleNamespace(tk="X", right="C", strike=110.0, expiration=None, qty=2), SimpleNamespace(right="P")
        spot = {"X": 100.0, "Y": float("nan")}
        need = [bt._cash_need(None, o, spot) for o in (("buy", "X", 10), ("buy", "Y", 5), ("sell_opt", "X", "P", 90.0, None, 3),
                                                     ("buyback", call), ("buyback", put), ("sell", "X", 10))]
        self.assertEqual(need, [1000.0, 0.0, 27000.0, 300.0, 0.0, 0.0])
