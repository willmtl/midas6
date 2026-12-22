"""Replay wheel_live.run() over the backtest's history with a fake IB: QQQ/SPY daily bars and the ThetaData end-of-day
chains stand in for IBKR. Each session the script runs at the close; its drafts fill at their limit on that close;
expiries settle on the close (assignment / called away); cash earns the T-bill rate. Compared with the engine's final
wheel at mid fills (fill=0.5): same trades and the same equity means the live script implements the backtested rule.

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/live/replay.py
"""
import os
import contextlib
import dataclasses
import io
import pathlib
import sys
from types import SimpleNamespace as NS

import pandas as pd

sys.modules["ib_async"] = NS(                                         # the real ib_async is not needed offline
    IB=None, util=NS(df=pd.DataFrame), LimitOrder=lambda a, n, px, **k: NS(action=a, totalQuantity=n, lmtPrice=px),
    Stock=lambda s, *a: NS(symbol=s, secType="STK", conId=s),
    Option=lambda s, e, k, r, *a, **kw: NS(symbol=s, secType="OPT", lastTradeDateOrContractMonth=e, strike=k, right=r))
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.experiments.wheel import earnings_block, rules, stats, wheel
from engine.live import wheel_live as W
from engine.live.tiebreak import spread, tied

CAP = 1e6


class FakeIB:
    def __init__(self, bt):
        self.bt, self.t, self.spy = bt, bt.t["QQQ"], bt.t["SPY"]
        self.cash, self.sh, self.shorts, self.orders = CAP, 0, [], []

    def surf(self, right):
        return self.t.surface(self.d, right, self.bt.rate[self.d])

    def row(self, c):
        s = self.surf(c.right)
        m = s[(s.strike == c.strike) & (s.expiration == pd.Timestamp(c.lastTradeDateOrContractMonth))] if s is not None else []
        return m.iloc[0] if len(m) else None

    def qualifyContracts(self, *cs):
        out = []
        for c in cs:
            if c.secType == "OPT" and not hasattr(c, "conId"):
                if self.row(c) is None:
                    c = None
                else:
                    c.conId = c.localSymbol = f"{c.lastTradeDateOrContractMonth}{c.right}{c.strike:g}"
            out.append(c)
        return out

    def reqHistoricalData(self, c, end, span, bar, what, rth):
        b = (self.t if c.symbol == "QQQ" else self.spy).bars[:self.d]
        b = b.iloc[-(756 if span == "3 Y" else 5):]
        o, cl = ("adj_open", "adj_close") if what == "ADJUSTED_LAST" else ("open", "close")
        return pd.DataFrame({"date": b.index, "open": b[o].values, "close": b[cl].values})

    def reqMktData(self, c):
        if c.secType == "STK":
            return NS(time=W.now_ny(), marketDataType=1, marketPrice=lambda: float(self.t.close[self.d]))
        r = self.row(c)
        return NS(time=W.now_ny(), marketDataType=1, contract=c, bid=-1, ask=-1, modelGreeks=None) if r is None else \
            NS(time=W.now_ny(), marketDataType=1, contract=c, bid=float(r.bid), ask=float(r.ask), modelGreeks=NS(delta=float(r.delta)))

    def reqSecDefOptParams(self, *a):
        s = pd.concat([self.surf("P"), self.surf("C")])
        return [NS(exchange="SMART", tradingClass="QQQ", strikes=sorted(s.strike.unique()),
                   expirations=sorted({e.strftime("%Y%m%d") for e in s.expiration}))]

    def managedAccounts(self):
        return ["paper"]

    def positions(self):
        return [NS(account="paper", contract=NS(symbol="QQQ", secType="STK"), position=self.sh, avgCost=0)] * bool(self.sh) + \
               [NS(account="paper", contract=c, position=-n, avgCost=px * 100) for c, n, px in self.shorts]

    def accountValues(self):
        return [NS(account="paper", tag="CashBalance", currency="USD", value=str(self.cash))]

    def placeOrder(self, c, o):                                       # --live path: fills at once at its limit
        self.orders.append((c, o))
        return NS(orderStatus=NS(status="Filled", filled=o.totalQuantity, avgFillPrice=o.lmtPrice))

    reqAllOpenOrders = portfolio = reqExecutions = lambda self: []      # one run a day: nothing executed before it
    sleep = cancelMktData = reqMarketDataType = lambda self, *a: None

    def close(self, d):
        """Fill the day's drafts at their limit, then settle expiring shorts on the close. Returns the equity."""
        S = float(self.t.close[d])
        for c, o in self.orders:
            if o.action == "SELL":
                self.cash += o.lmtPrice * 100 * o.totalQuantity; self.shorts.append((c, o.totalQuantity, o.lmtPrice))
            else:
                self.cash -= o.lmtPrice * 100 * o.totalQuantity; self.shorts = [x for x in self.shorts if x[0].conId != c.conId]
        self.orders = []
        for x in [x for x in self.shorts if pd.Timestamp(x[0].lastTradeDateOrContractMonth) <= d]:
            c, n, _ = x; self.shorts.remove(x)
            if c.right == "P" and S < c.strike:
                self.cash -= c.strike * 100 * n; self.sh += 100 * n
            elif c.right == "C" and S > c.strike:
                self.cash += c.strike * 100 * n; self.sh -= 100 * n
        return self.cash + self.sh * S - sum(n * 100 * max(c.strike - S if c.right == "P" else S - c.strike, 0) for c, n, _ in self.shorts)


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    blk = earnings_block(pd.DatetimeIndex(bt.sessions))
    base = wheel(bt, "QQQ", rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=False, cd=0.5, cap=CAP, puts=~blk, fill=0.5)[0]
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)   # the live tie rule: tighter spread / mid
    want, wlog = wheel(bt, "QQQ", rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=False, cd=0.5, cap=CAP, puts=~blk, fill=0.5)

    W.STATE = pathlib.Path("/tmp/wheel_state.json"); W.STATE.unlink(missing_ok=True)
    W.OVL = pathlib.Path("/tmp/replay_no_overlays.json"); W.OVL.unlink(missing_ok=True)   # never the live overlays legs
    W.earnings_soon = lambda d: ["block"] if blk.get(pd.Timestamp(d), False) else []
    W.now_ny = lambda: (W.CAL.session_close(ib.d) - pd.Timedelta(minutes=15)).tz_convert(W.NY).to_pydatetime()  # 15:45, 12:45 on early closes (else allowed() blocks them)
    ib, eq, log, out = FakeIB(bt), {}, [], io.StringIO()
    sess = [d for d in bt.sessions if d in bt.t["QQQ"].close.index]
    for i, d in enumerate(sess):
        ib.cash += ib.cash * bt.rate.get(d, 0) / 252
        ib.d = d
        if i:                                                         # day 0 has no completed bar before it
            with contextlib.redirect_stdout(out):
                W.run(ib, NS(dry=False, live=True, max=0, reach=0, lev=1.0), d.date())
        log += [(d, o.action, c.right, c.strike, c.lastTradeDateOrContractMonth) for c, o in ib.orders]
        eq[d] = ib.close(d)
    got = pd.Series(eq)

    sells = lambda L: {(pd.Timestamp(x[0]), x[1][-1], float(x[2])) for x in L if str(x[1]).startswith("sold")}
    a, b = sells(wlog), {(d, r, k) for d, act, r, k, _ in log if act == "SELL"}
    print(f"backtest sells {len(a)}, live sells {len(b)}, same {len(a & b)}")
    print("backtest only", sorted(a - b)[:8]); print("live only", sorted(b - a)[:8])
    rolls = lambda L: sorted(pd.Timestamp(x[0]) for x in L if x[1] == "rolled")
    print(f"rolls: backtest {len(rolls(wlog))}, live {sum(act == 'BUY' for _, act, *_ in log)}")
    for name, e in (("backtest fill=0.5 (data-order ties)", base), ("backtest fill=0.5, tighter-spread ties", want), ("live replay", got)):
        s = stats(e)
        print(name, " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()))
    r = pd.DataFrame({"bt": want.pct_change(), "live": got.pct_change()}).dropna(); diff = (r.live - r.bt).abs()
    sh = lambda x: x.mean() / x.std() * 252 ** .5
    print("daily return std: backtest", f"{r.bt.std():.5f}", "live", f"{r.live.std():.5f}", "| mean", f"{r.bt.mean():.6f}", f"{r.live.mean():.6f}")
    print("Sharpe without the 10 largest return gaps:", {k: round(sh(r.drop(diff.nlargest(10).index)[k]), 3) for k in r})
    print("largest gaps:\n", r.assign(diff=diff).nlargest(6, "diff").round(4).to_string())
    print("max equity gap %", f"{(got / want.reindex(got.index) - 1).abs().max() * 100:.2f}")
    pathlib.Path("engine/live/state").mkdir(exist_ok=True)
    _dst = pathlib.Path("engine/live/state/replay.txt")
    _tmp = _dst.with_name(_dst.name + ".tmp")
    _tmp.write_text(out.getvalue() + "\n".join(map(str, wlog)))
    os.replace(_tmp, _dst)
    print({k: out.getvalue().count(k) for k in ("No liquid", "+roll flagged", "assignment", "no call signal", "No put")})


if __name__ == "__main__":
    main()
