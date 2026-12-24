"""Offline edge cases for ledger integrity and daily report reconciliation."""
import unittest
from types import SimpleNamespace

import numpy as np
import pandas as pd

from engine.backtest import Backtest, Policy, SLEEVE, Ticker, pick
from engine.config import Config, Costs
from engine.events import EventRisk
from engine.metrics import stats
from engine.portfolio import Portfolio

FREE = Costs(stock_per_share=0, stock_min=0, option_per_contract=0)
D = pd.bdate_range("2026-11-16", periods=4)


def simulation(prices, orders=(), splits=None, reports=(), quotes=None, sleeve=None):
    bt = Backtest.__new__(Backtest)
    bt.cfg = Config(capital=100000, costs=FREE)
    days = bt.sessions = D[:len(prices)]
    bt.rate = pd.Series(0., index=days)
    bt.fx = pd.Series(1., index=days)
    tk = SimpleNamespace(close=pd.Series(prices, index=days), splits=splits or {}, divs={},
                         sidx=dict(zip(days, range(len(days)))),
                         events=EventRisk(days, reports, bt.cfg.earnings),
                         quote=lambda d, *_: (quotes or {}).get(d))
    bt.t = {"X": tk}
    bt._decide = lambda *args: list(orders) if args[2] == 0 else []
    return bt.run(Policy("synthetic", sleeve=sleeve))


class AccountingTest(unittest.TestCase):
    def test_missing_ask_reconciles(self):
        r = simulation([100, 100, 90], [("sell_opt", "X", "P", 100, D[3], 1)], quotes={D[1]: (2, 2.1)})
        self.assertEqual(r["equity"].iloc[-1], 99200)
        self.assertEqual(r["marks"][D[2]]["X"], (0, -1000))

    def test_missing_bar_carries_value_without_creating_a_fill(self):
        r = simulation([100, 100, np.nan], [("buy", "X", 10)])
        self.assertEqual(r["marks"][D[2]]["X"][0], 1000)
        self.assertAlmostEqual(r["gross"].iloc[-1], .01)

    def test_sleeve_split_has_no_economic_return(self):
        r = simulation([100, 50], splits={D[1]: 2}, sleeve="X")
        self.assertEqual(r["equity"].iloc[-1], 100000)
        self.assertEqual(r["portfolio"].shares[SLEEVE], 1980)

    def test_split_on_missing_session_has_no_jump(self):
        r = simulation([100, np.nan, 50], splits={D[1]: 2}, sleeve="X")
        self.assertEqual(r["equity"].tolist(), [100000] * 3)
        self.assertEqual(r["marks"][D[1]][SLEEVE][0], 99000)

    def test_earnings_session_zero(self):
        r = simulation([100, 100], [("buy", "X", 10)], reports=[1])
        self.assertAlmostEqual(r["event_stress"].loc[D[1], "s10"], .001)

    def test_crossed_quote(self):
        frame = pd.DataFrame([dict(right="P", strike=100, expiration=D[3], bid=3, ask=2, dte=7, delta=-.2)])
        self.assertIsNone(pick(frame, .2, 7, (.1, .3), FREE))
        ticker = Ticker.__new__(Ticker)
        ticker.chain = {D[0]: frame}
        self.assertIsNone(ticker.quote(D[0], "P", 100, D[3]))

    def test_invalid_orders_leave_no_trace(self):
        for method, args in [("buy", (1, np.nan)), ("buy", (1, -1)), ("buy", (np.nan, 1)),
                             ("sell_option", ("X", 100, D[3], 1, 1)),
                             ("sell_option", ("P", 100, D[3], 1, np.nan)),
                             ("sell_option", ("P", -1, D[3], 1, 1))]:
            with self.subTest(method=method, args=args):
                p = Portfolio(100000, FREE)
                with self.assertRaises(ValueError):
                    getattr(p, method)(D[0], "X", *args)
                self.assertEqual((p.cash, p.ledger, p.shorts), (100000, [], []))

    def test_duplicate_buyback_is_atomic(self):
        p = Portfolio(100000, FREE)
        p.sell_option(D[0], "X", "P", 100, D[3], 1, 2)
        option = p.shorts[0]
        p.buy_back(D[1], option, 1)
        with self.assertRaises(ValueError):
            p.buy_back(D[2], option, 1)
        self.assertEqual((p.cash, len(p.ledger)), (100100, 4))

    def test_calendar_alignment(self):
        # Strategy skips day 2. A comparison must span the same endpoints.
        bench = pd.Series([100., 110., 90., 108.], index=D)
        self.assertAlmostEqual(stats(bench.drop(D[1]), bench)["beta"], 1.)

    def test_missing_benchmark_mark(self):
        eq = pd.Series([100., 110., 90., 108.], index=D)
        self.assertTrue(np.isnan(stats(eq, eq.mask(eq.index == D[1]))["beta"]))
