"""overlays_live.run() day by day against a fake IBKR (simulated fills and drafts): S put spread buy days, 4x take profit, expiry,
re-strike after a rally, retired H, D at 3% of equity, P only below the 200d, and no leg shared with another overlay."""
import datetime as dt
import pathlib
import sys
import tempfile
import types
import unittest
from types import SimpleNamespace as N

sys.modules.setdefault("ib_async", types.SimpleNamespace(IB=0, ComboLeg=0, Contract=0, LimitOrder=0, Option=0, Stock=0, util=0))
sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "live"))
import pandas as pd
import overlays_live as O

W = O.W
O.ComboLeg, O.Contract, O.Stock = lambda **k: k, lambda **k: N(**k), lambda *a: N(symbol=a[0])
O.LimitOrder = lambda *a, **k: N(args=a, **k)
EXP = "20270122"


class Fake:
    """IBKR: spot, put/call mids by (right, strike), positions by conId, every placed order kept."""
    def __init__(self, spot, prices, positions=None):
        self.spot, self.prices, self.pos, self.orders = spot, prices, positions or {}, []

    def ticker(self, right, k, exp=EXP):
        m = self.prices.get((right, k), 1.0) + (exp == EXP)             # ~30 DTE worth 1 more than ~7 DTE
        c = N(conId=hash((right, k, exp)) % 10**8, strike=k, right=right, lastTradeDateOrContractMonth=exp, symbol="QQQ", secType="OPT")
        return N(time=W.now_ny(), marketDataType=1, bid=m - 0.05, ask=m + 0.05, contract=c)

    managedAccounts = lambda self: ["paper"]
    reqAllOpenOrders = reqExecutions = portfolio = lambda self: []
    qualifyContracts = lambda self, *c: [N(conId=1, symbol="QQQ")]
    reqMktData = lambda self, c: N(time=W.now_ny(), marketDataType=1, marketPrice=lambda: self.spot)
    sleep = lambda self, s: None
    placeOrder = lambda self, bag, o: self.orders.append((o.orderRef, o.args[1], [l["action"] for l in bag.comboLegs])) or N(orderStatus=N(status="Filled", filled=o.args[1], avgFillPrice=o.args[2]))
    accountValues = lambda self: [N(account="paper", tag="CashBalance", currency="USD", value="300000"), N(account="paper", tag="ExcessLiquidity", currency="USD", value="200000"),
                                  N(account="paper", tag="NetLiquidation", currency="USD", value="300000")]

    def positions(self):
        return [N(account="paper", contract=N(conId=i, symbol="QQQ", secType="OPT", right="P", strike=0), position=q) for i, q in self.pos.items()]


class RunTest(unittest.TestCase):
    def setUp(self):
        for m, k in ((O, "opt"), (O, "near"), (W, "bars"), (W, "pick"), (W, "OVL"), (W, "now_ny"), (W, "STOP")):   # patched below: restore for other tests
            self.addCleanup(setattr, m, k, getattr(m, k))
        W.OVL = pathlib.Path(tempfile.mkdtemp()) / "ovl.json"
        W.STOP = W.OVL.with_name("STOP")
        self.args = N(dry=False, live=True, reach=0)

    def day(self, ib, today, prev_close, closes=()):
        W.now_ny = lambda: dt.datetime.combine(today, dt.time(15, 45), W.NY)
        closes = [*closes, prev_close]
        idx = pd.bdate_range(end=W.CAL.previous_session(today), periods=len(closes))
        W.bars = lambda *a: pd.DataFrame({"open": closes, "close": closes}, idx)
        W.pick = lambda ib_, stk, right, d, spot, t, rng: ib.ticker(right, round(spot * (0.97 if right == "P" else 1.03)), "20261231")
        O.opt = lambda ib_, right, k, exp, **_: ib.ticker(right, k, exp)
        O.near = lambda ib_, stk, right, k, dte, t: ib.ticker(right, round(k))
        ib.orders = []
        O.run(ib, self.args, today)
        return [(r, n) for r, n, _ in ib.orders], O.load()

    def hold(self, ib, st):
        ib.pos = {i: 10 * sg for s in st["legs"].values() for i, _, _, _, sg in s["legs"]}

    def test_first_session_rerun_does_not_close_new_spread(self):
        ib = Fake(600, {("P", 588): 4, ("P", 552): 0})
        date = dt.date(2027, 1, 4)
        _, st = self.day(ib, date, 600)
        self.hold(ib, st)
        orders, _ = self.day(ib, date, 600)
        self.assertFalse(any(ref == "ovl-S-close" for ref, _ in orders))

    def test_no_open_without_equity(self):
        ib = Fake(600, {("P", 588): 4, ("P", 552): 0})
        ib.accountValues = lambda: []
        orders, _ = self.day(ib, dt.date(2026, 12, 21), 600)
        self.assertFalse(orders)

    def test_retry_after_no_pair(self):
        ib = Fake(600, {})
        _, st = self.day(ib, dt.date(2026, 12, 21), 600)
        self.assertNotIn("s_last", st)
        ib.prices = {("P", 588): 4, ("P", 552): 0}
        orders, st = self.day(ib, dt.date(2026, 12, 22), 600)
        self.assertIn(("ovl-S-open", 5), orders)
        self.assertEqual(st["s_last"], 600)

    def test_draft_close_preserves_old_legs(self):
        ib = Fake(600, {("P", 588): 4, ("P", 552): 0})
        _, st = self.day(ib, dt.date(2026, 12, 21), 600)
        self.hold(ib, st)
        self.args.live = False
        orders, next_state = self.day(ib, dt.date(2027, 1, 4), 600)
        self.assertIn(("ovl-S-close", 10), orders)
        self.assertNotIn(("ovl-S-open", 5), orders)
        self.assertEqual(next_state["legs"]["S"], st["legs"]["S"])

    def test_missing_expiry_quote(self):
        ib = Fake(600, {("P", 588): 4, ("P", 552): 0})
        _, st = self.day(ib, dt.date(2026, 12, 21), 600)
        self.hold(ib, st)
        ticker = ib.ticker
        ib.ticker = lambda r, k, exp=EXP: None if k == 552 else ticker(r, k, exp)
        orders, next_state = self.day(ib, dt.date(2027, 1, 22), 600)
        self.assertFalse(any(ref == "ovl-S-close" for ref, _ in orders))
        self.assertIn("S", next_state["legs"])

    def test_days(self):
        prices = {("P", 588): 4.0, ("P", 552): 0.0, ("P", 606): 4.0, ("P", 569): 0.0}
        ib = Fake(600, prices)
        o, st = self.day(ib, dt.date(2026, 12, 21), 600)                 # first run: S bought now, D at 3%
        self.assertIn(("ovl-S-open", 5), o)                              # 300k / (100 x 600) = 5 spreads
        self.assertEqual([k for _, _, k, _, _ in st["legs"]["S"]["legs"]], [588, 552])
        self.assertAlmostEqual(st["legs"]["S"]["debit"], 4.0)
        self.assertEqual(st["s_last"], 600)
        self.assertNotIn("H", st["legs"])
        self.assertIn(("ovl-D-open", 45), o)                             # 3% x 300k / $200 a calendar

        st["legs"].pop("D"); O.save(st); self.hold(ib, st)
        ib.spot, prices[("P", 588)], prices[("P", 552)] = 595, 11.0, 2.0   # worth 9 < 4 x 4
        o, st = self.day(ib, dt.date(2026, 12, 22), 600)
        self.assertNotIn("ovl-S-close", [r for r, _ in o])

        prices[("P", 588)], prices[("P", 552)] = 24.0, 7.0                # worth 17 >= 16: take profit, no new one
        o, st = self.day(ib, dt.date(2026, 12, 23), 595)
        self.assertEqual([r for r, _ in o if "S" in r], ["ovl-S-close"])
        self.assertNotIn("S", st["legs"])

        ib.pos, ib.spot = {}, 618.5                                        # +3% over the last buy day's 600: re-strike
        o, st = self.day(ib, dt.date(2026, 12, 28), 612)
        self.assertIn(("ovl-S-open", 5), o)
        self.assertEqual(st["s_last"], 618.5)

        self.hold(ib, st)                                                  # first session of January: close + new one
        o, st = self.day(ib, dt.date(2027, 1, 4), 618)
        self.assertEqual([r for r, _ in o if "S" in r], ["ovl-S-close", "ovl-S-open"])

    def test_expiry_and_h(self):
        ib = Fake(600, {})
        st = {"sent": [], "s_last": 600, "legs": {
            "S": {"day": "2026-12-01", "debit": 4.0, "legs": [[11, "P", 588, "20261223", 1], [12, "P", 552, "20261223", -1]]},
            "H": {"day": "2026-12-01", "legs": [[13, "P", 580, "20270115", 1]]}}}
        O.save(st); ib.pos = {11: 5, 12: -5, 13: 3}
        o, st = self.day(ib, dt.date(2026, 12, 23), 600)                  # S expires today; H kept till January
        self.assertIn(("ovl-S-close", 5), o)
        self.assertNotIn("ovl-H-close", [r for r, _ in o])
        o, st = self.day(ib, dt.date(2027, 1, 4), 600)                    # H closed, never re-bought
        self.assertIn(("ovl-H-close", 3), o)
        self.assertNotIn("ovl-H-open", [r for r, _ in o])

    def test_expiry_close_with_no_bid_short(self):
        """D's expiring short call shows no bid (0 / 0.10): buy-to-close at its ask side still closes all four legs."""
        ib = Fake(600, {("C", 618): 0.05})                                 # weekly 618 call: bid 0.00, ask 0.10
        st = {"sent": [], "s_last": 600, "legs": {"D": {"day": "2026-12-11", "legs": [
            [21, "P", 582, "20261218", -1], [22, "C", 618, "20261218", -1], [23, "P", 582, EXP, 1], [24, "C", 618, EXP, 1]]}}}
        O.save(st); ib.pos = {21: -10, 22: -10, 23: 10, 24: 10}
        o, st = self.day(ib, dt.date(2026, 12, 18), 600)
        self.assertIn(("ovl-D-close", 10), o)
        sell = ib.ticker("C", 618, "20261218")                              # a zero bid is never sold into
        self.assertEqual(O.send(ib, self.args, {"sent": []}, "X", "open", [(sell, -1)], 1, "t", dt.date(2026, 12, 18)), 0)

    def test_no_shared_leg(self):
        ib = Fake(600, {("P", 587): 4.5, ("P", 552): 1.0})
        D = ib.ticker("P", 588).contract.conId                              # D already holds the 588 put
        O.save({"sent": [], "legs": {"D": {"day": "2026-12-18", "legs": [[D, "P", 588, EXP, 1]]}}})
        ib.pos = {D: 5}
        o, st = self.day(ib, dt.date(2026, 12, 21), 600)
        self.assertEqual([k for _, _, k, _, _ in st["legs"]["S"]["legs"]], [587, 552])


    def test_p_down_regime_only(self):
        ib = Fake(600, {})
        o, st = self.day(ib, dt.date(2027, 1, 11), 600, [500] * 199)      # QQQ above its 200d: no P
        self.assertNotIn("P", st["legs"])
        o, st = self.day(ib, dt.date(2027, 1, 12), 600, [700] * 199)      # below, but not the week's first session
        self.assertNotIn("P", st["legs"])

    def test_p_open_and_expiry(self):
        ib = Fake(600, {})
        o, st = self.day(ib, dt.date(2027, 1, 11), 600, [700] * 199)      # Monday, below the 200d
        self.assertIn(("ovl-P-open", 2), o)                              # int(0.54 x 300k / (100 x 600))
        self.assertEqual([(k, sg) for _, _, k, _, sg in st["legs"]["P"]["legs"]], [(594, 1), (576, -2)])
        self.hold(ib, st)                                                # 10 long, 20 short: 10 ratios
        o, st = self.day(ib, dt.date(2027, 1, 22), 600, [700] * 199)
        self.assertIn(("ovl-P-close", 10), o)
        self.assertNotIn("P", st["legs"])


if __name__ == "__main__":
    unittest.main()
