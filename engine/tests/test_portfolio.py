import datetime as dt
import unittest
from engine.config import Costs
from engine.portfolio import Portfolio

D0, D1 = dt.date(2024, 1, 2), dt.date(2024, 1, 19)
FREE = Costs(stock_per_share=0, stock_min=0, option_per_contract=0)


class PortfolioTest(unittest.TestCase):
    def test_put_expires_worthless_keeps_premium(self):
        p = Portfolio(100_000, FREE)
        p.sell_option(D0, "X", "P", 100, D1, 2, 1.50)
        self.assertEqual(p.free_cash(), 100_000 + 300 - 20_000)
        p.expire(D1, {"X": 101})
        self.assertEqual((p.cash, p.shorts, p.shares.get("X", 0)), (100_300, [], 0))

    def test_put_assignment_buys_shares_at_strike(self):
        p = Portfolio(100_000, FREE)
        p.sell_option(D0, "X", "P", 100, D1, 1, 2.0)
        p.expire(D1, {"X": 90})
        self.assertEqual(p.shares["X"], 100)
        self.assertEqual(p.cash, 100_000 + 200 - 10_000)
        self.assertEqual(p.basis["X"], 9_000)                       # shares enter at spot; option leg books the loss
        self.assertEqual(p.value({"X": 90}, lambda s: None), 100_000 + 200 - 1_000)
        self.assertEqual(p.ledger[-1]["realized"], (2.0 - 10) * 100)

    def test_put_must_be_cash_secured(self):
        p = Portfolio(15_000, FREE)
        p.sell_option(D0, "X", "P", 100, D1, 1, 1.0)
        with self.assertRaises(ValueError):                         # 2nd put: collateral already committed
            p.sell_option(D0, "Y", "P", 100, D1, 1, 1.0)
        with self.assertRaises(ValueError):                         # no duplicate exposure via stock either
            p.buy(D0, "X", 100, 100)

    def test_no_naked_or_double_covered_call(self):
        p = Portfolio(100_000, FREE)
        with self.assertRaises(ValueError):
            p.sell_option(D0, "X", "C", 110, D1, 1, 1.0)
        p.buy(D0, "X", 100, 100)
        p.sell_option(D0, "X", "C", 110, D1, 1, 1.0)
        with self.assertRaises(ValueError):
            p.sell_option(D0, "X", "C", 115, D1, 1, 1.0)
        with self.assertRaises(ValueError):                         # can't sell the collateral first
            p.sell(D0, "X", 100, 100)

    def test_call_assignment_sells_shares(self):
        p = Portfolio(100_000, FREE)
        p.buy(D0, "X", 100, 100)
        p.sell_option(D0, "X", "C", 105, D1, 1, 1.0)
        p.expire(D1, {"X": 120})
        self.assertEqual((p.shares["X"], p.cash), (0, 100_000 - 10_000 + 100 + 10_500))
        self.assertEqual(p.ledger[-1]["realized"], (1.0 - 15) * 100)    # option leg vs spot
        self.assertEqual(p.ledger[-1]["stock_realized"], 12_000 - 10_000)

    def test_buyback_is_separate_ledger_rows(self):
        p = Portfolio(100_000, Costs(option_per_contract=1.0))
        p.sell_option(D0, "X", "P", 100, D1, 3, 2.0)
        p.buy_back(D0, p.shorts[0], 0.5)
        kinds = [r["kind"] for r in p.ledger]
        self.assertEqual(kinds, ["sell_P", "fee", "buyback_P", "fee"])
        self.assertEqual(p.cash, 100_000 + 600 - 150 - 6)
        self.assertEqual(p.ledger[2]["realized"], 450)

    def test_mark_uses_ask_and_dividends_interest(self):
        p = Portfolio(10_000, FREE)
        p.buy(D0, "X", 50, 100)
        p.dividend(D0, "X", 0.5)
        p.interest(D0, 0.0365, 10)
        self.assertAlmostEqual(p.cash, 5_000 + 25 + 5_025 * 0.0365 * 10 / 365)
        self.assertAlmostEqual(p.value({"X": 110}, lambda s: None), p.cash + 5_500)

    def test_split_multiplies_shares(self):
        p = Portfolio(100_000, FREE)
        p.buy(D0, "X", 10, 400)
        p.split(D1, "X", 4)
        self.assertEqual(p.shares["X"], 40)
        self.assertEqual(p.value({"X": 100}, lambda s: None), 100_000)


if __name__ == "__main__":
    unittest.main()
