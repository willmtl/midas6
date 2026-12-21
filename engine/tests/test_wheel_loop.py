"""The live wheel must not churn: run() is called far too often, against a fake IB that fills every order, while the price
keeps meeting the +roll condition. Whatever the schedule does, one sale and one buyback a day is the most allowed."""
import contextlib
import datetime as dt
import io
import pathlib
import sys
import tempfile
import types
import unittest
from collections import Counter
from types import SimpleNamespace as NS
from unittest import mock

import pandas as pd

sys.modules.setdefault("ib_async", types.SimpleNamespace(IB=0, ComboLeg=0, Contract=0, LimitOrder=0, Option=0, Stock=0, util=0))   # not needed offline
from engine.live import wheel_live as W

MON = dt.date(2026, 11, 30)


class FakeIB:
    """Fills everything at once. Every new quote is 1 lower in QQQ and cheaper in the put: +roll is always due."""
    fill = 1.0

    def __init__(self):
        self.day, self.tick, self.pos, self.trades, self.sent, self.n = MON, 0, {}, [], [], 0

    def spot(self):
        return 600 - self.tick * 0.01

    def new_put(self):
        self.n += 1
        exp = (self.day + dt.timedelta(days=7)).strftime("%Y%m%d")
        return NS(symbol="QQQ", secType="OPT", conId=self.n, localSymbol=f"put{self.n}", right="P", strike=550.0,
                  lastTradeDateOrContractMonth=exp)

    def quote(self, c):
        return NS(contract=c, bid=4 - self.tick * 1e-4, ask=4.00001 - self.tick * 1e-4, modelGreeks=None)

    def reqMktData(self, c):
        return NS(marketPrice=self.spot) if c.secType == "STK" else self.quote(c)

    def qualifyContracts(self, *cs):
        return list(cs)

    def positions(self):
        return [NS(contract=c, position=-n) for c, n in self.pos.values() if n]

    def accountValues(self):
        return [NS(tag="CashBalance", currency="USD", value="200000")]

    def placeOrder(self, c, o):
        f = int(o.totalQuantity * self.fill)
        if any(o is x for x in self.sent):                                      # a new limit on the same order
            return NS(orderStatus=NS(status="Submitted", filled=f, avgFillPrice=0))
        self.sent.append(o)
        self.trades.append((self.day, o.action, c.conId, f))
        n = self.pos.get(c.conId, (c, 0))[1] + (f if o.action == "SELL" else -f)
        self.pos[c.conId] = (c, n)
        return NS(orderStatus=NS(status="Filled" if f == o.totalQuantity else "Submitted", filled=f, avgFillPrice=o.lmtPrice))

    def reqExecutions(self):
        at = dt.datetime.combine(self.day, dt.time(20, 45), dt.timezone.utc)
        return [NS(contract=NS(symbol="QQQ", secType="OPT"), execution=NS(side="SLD" if a == "SELL" else "BOT", time=at))
                for d, a, _, f in self.trades if d == self.day and f]

    reqAllOpenOrders = portfolio = lambda self: []
    sleep = cancelOrder = lambda self, *a: None


class LoopTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.ib, self.out = FakeIB(), io.StringIO()
        idx = pd.bdate_range("2026-10-01", "2027-03-31")
        bars = pd.DataFrame({"open": 600.0, "close": 600.0}, idx)
        for k, v in dict(STATE=pathlib.Path(self.tmp.name) / "s.json", OVL=pathlib.Path(self.tmp.name) / "o.json", earnings_soon=lambda d: [],
                         bars=lambda *a, **k: bars, call_signal=lambda q, s: pd.Series(False, q.index),
                         Stock=lambda s, *a: NS(symbol=s, secType="STK", conId=s),
                         LimitOrder=lambda a, n, px, **k: NS(action=a, totalQuantity=n, lmtPrice=px),
                         pick=lambda ib, *a: ib.quote(ib.new_put())).items():
            p = mock.patch.object(W, k, v); p.start(); self.addCleanup(p.stop)

    def run_once(self, **kw):
        self.ib.tick += 1
        with contextlib.redirect_stdout(self.out):
            W.run(self.ib, NS(**dict(dict(dry=False, live=True, max=0, reach=0, lev=1.0), **kw)), self.ib.day)

    def days(self, n):
        for d in pd.bdate_range(MON, periods=n):
            self.ib.day = d.date()
            yield self.ib.day

    def per_day(self):
        return Counter((d, a) for d, a, *_ in self.ib.trades)

    def test_thirty_runs_in_one_day_make_one_sale(self):
        for _ in range(30):
            self.run_once()
        self.assertEqual([t[1] for t in self.ib.trades], ["SELL"])

    def test_thirty_runs_a_day_for_eight_weeks(self):
        for _ in self.days(40):
            for _ in range(30):
                self.run_once()
        self.assertLessEqual(max(self.per_day().values()), 1)
        self.assertGreater(sum(t[1] == "BUY" for t in self.ib.trades), 10)      # rolls still happen
        for d, a, c, _ in self.ib.trades:                                       # nothing is bought back the day it was sold
            self.assertFalse(a == "BUY" and (d, "SELL", c) in {t[:3] for t in self.ib.trades})

    def test_often_is_the_same_as_once_a_day(self):
        """The guard must not change the strategy: once a day and 30 times a day trade the same days."""
        got = []
        for runs in (1, 30):
            self.ib = FakeIB(); W.STATE.unlink(missing_ok=True)
            for _ in self.days(40):
                for _ in range(runs):
                    self.run_once()
            got.append([t[:3] for t in self.ib.trades])
        self.assertEqual(*got)
        self.assertNotIn("LOOP GUARD: 3", self.out.getvalue())                  # the weekly breaker never bites a correct run

    def test_lost_state_file_same_day(self):
        self.run_once()
        self.ib.pos.clear(); W.STATE.unlink()                                  # position closed by hand, state gone
        self.run_once()
        self.assertEqual(len(self.ib.trades), 1)                               # IBKR's own executions stop the second sale

    def test_unfilled_order_is_not_retried_the_same_day(self):
        self.ib.fill = 0
        for _ in range(5):
            self.run_once()
        self.assertEqual(len(self.ib.trades), 1)
        self.ib.day += dt.timedelta(days=1); self.run_once()
        self.assertEqual(len(self.ib.trades), 2)

    def test_crash_after_sending_does_not_resend(self):
        real = self.ib.placeOrder
        def boom(c, o):
            self.ib.trades.append((self.ib.day, o.action, c.conId, 0)); raise ConnectionError
        self.ib.placeOrder = boom
        with self.assertRaises(ConnectionError):
            self.run_once()
        self.ib.placeOrder = real; self.run_once()
        self.assertEqual(len(self.ib.trades), 1)

    def test_weekly_breaker(self):
        self.run_once()
        c = next(iter(self.ib.pos))
        s = W.json.loads(W.STATE.read_text())
        self.ib.day = MON + dt.timedelta(days=4)
        s["orders"] = [[(MON + dt.timedelta(days=i)).isoformat(), "BUY", 90 + i, 3] for i in (1, 2, 3)]
        s["roll"] = {"id": str(c), "day": (MON + dt.timedelta(days=3)).isoformat()}
        W.STATE.write_text(W.json.dumps(s)); self.run_once()
        self.assertEqual(len(self.ib.trades), 1)
        self.assertIn("LOOP GUARD: 3", self.out.getvalue())

    def test_rolls_all_three_contracts(self):
        for _ in self.days(3):                                                  # sold, flagged, rolled
            self.run_once()
        self.assertEqual([(t[1], t[3]) for t in self.ib.trades], [("SELL", 3), ("BUY", 3), ("SELL", 3)])

    def test_partial_buyback_finishes_next_day_before_selling(self):
        for i, _ in enumerate(self.days(4)):
            self.ib.fill = 0.67 if i == 2 else 1.0                              # day 3: 2 of 3 bought back
            self.run_once()
        self.assertEqual([(t[1], t[3]) for t in self.ib.trades], [("SELL", 3), ("BUY", 2), ("BUY", 1), ("SELL", 3)])

    def test_overlay_short_is_not_the_wheels(self):
        """An overlays_live.py short put (listed in overlays_state.json) must not stop the wheel from selling its own."""
        c = self.ib.new_put()
        self.ib.pos[c.conId] = (c, 2)
        W.OVL.write_text(W.json.dumps({"legs": {"A": {"day": "2026-11-27", "legs": [[c.conId, "P", 550.0, "x", -1]]}}}))
        self.run_once()
        self.assertEqual([t[1] for t in self.ib.trades], ["SELL"])

    def test_dry_run_writes_and_sends_nothing(self):
        self.run_once(dry=True, live=False)
        self.assertFalse(self.ib.trades or W.STATE.exists())


if __name__ == "__main__":
    unittest.main()
