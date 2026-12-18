"""Standalone cash-secured QQQ short put, 0.20 delta: take profit at 50% of the credit and/or stop at the breakeven
(QQQ <= strike - credit: buy back at the ask), then sell a new 0.20d put the same close, vs hold to expiry (then sell a new
one at the expiry close). EOD = checked at the close; 5m = checked on cached 5-min NBBO + QQQ 5-min lows (fill at the
ask on the snapshot after the trigger bar; re-sell still at the close; no 5-min file = EOD check, counted). One put at a time, contracts = equity / strike
(fractional, 1x cash-secured), collateral earns the 3m T-bill. Sells at the bid, buys at the ask, $0.65/contract;
settled at intrinsic on the expiry close (cash, no shares). Daily mark at the ask; missing quote = max(intrinsic, last
ask), counted. IS <= 2023, OOS 2024+. Run: python -m engine.experiments.qqq_put_take50"""
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, Ticker, pick

bt = Backtest(universe=["QQQ"])
cfg = bt.cfg
fee = cfg.costs.option_per_contract / 100
t = Ticker("QQQ", bt.spy_close, cfg, range(bt.sessions[0].year, bt.sessions[-1].year + 1))
idx = t.close.index[t.close.index >= min(t.chain)]


def intraday(d, pos, take, stop):
    """First 5-min exit price (ask) for the held put on day d, None if no trigger, False if no 5-min data."""
    f = data.ROOT / f"chain5m/QQQ/{d:%Y%m%d}_{pos['exp']:%Y%m%d}.parquet"
    if not f.exists():
        return False
    c = pd.read_parquet(f)
    c = c[(c.strike == pos["K"]) & (c.right == "P") & (c.ask > 0)].set_index("timestamp").ask
    low = data.bars_5m("QQQ", d.date().isoformat()).low if stop else pd.Series(dtype=float)
    for ts, a in c.items():
        hit = stop and (low[(low.index < ts) & (low.index >= ts - pd.Timedelta(minutes=5))] <= pos["K"] - pos["credit"]).any()
        if hit or (take and a + fee <= 0.5 * pos["credit"]):
            return a
    return None


def run(dte, take, stop=0, fill="eod"):
    E, pos, eq, missing, n, ntake, nstop, nofile = 1.0, None, {}, 0, 0, 0, 0, 0
    for i, d in enumerate(idx):
        X = t.close[d]
        if i:
            E += E * bt.rate[idx[i - 1]] * (d - idx[i - 1]).days / 365
        if pos is not None:
            intr = max(pos["K"] - X, 0)
            if d >= pos["exp"]:
                E -= pos["q"] * intr
                pos = None
            else:
                q = t.quote(d, "P", pos["K"], pos["exp"])
                if q is None or q[1] <= 0:
                    missing += 1
                else:
                    pos["ask"] = q[1]
                a = max(intr, pos["ask"])
                hit = stop and X <= pos["K"] - pos["credit"]
                out = hit or (take and a + fee <= 0.5 * pos["credit"])
                if fill == "5m" and (take or stop):
                    x = intraday(d, pos, take, stop)
                    if x is False:
                        nofile += 1                            # no 5-min file: EOD check
                    else:
                        out = x is not None
                        a, hit = (x, x + fee > 0.5 * pos["credit"]) if out else (a, False)
                if out:
                    E -= pos["q"] * (a + fee)
                    pos, ntake, nstop = None, ntake + (not hit), nstop + bool(hit)
        if pos is None:
            r = pick(t.surface(d, "P", bt.rate[d]), 0.20, dte, (0.10, 0.30), cfg.costs)
            if r is not None:
                q = E / r.strike
                E += q * (r.bid - fee)
                pos, n = dict(K=r.strike, exp=r.expiration, q=q, ask=r.ask, credit=r.bid - fee), n + 1
        eq[d] = E - (pos["q"] * max(max(pos["K"] - X, 0), pos["ask"]) if pos else 0)
    return pd.Series(eq), n, ntake, nstop, missing, nofile


def stats(eq):
    r = eq.pct_change().dropna()
    yrs = (eq.index[-1] - eq.index[0]).days / 365.25
    return (f"CAGR {((eq.iloc[-1] / eq.iloc[0]) ** (1 / yrs) - 1) * 100:5.1f}%  Sharpe {r.mean() / r.std() * np.sqrt(252):5.2f}  "
            f"DD {(eq / eq.cummax() - 1).min() * 100:6.1f}%")


qqq = t.ind.adj.reindex(idx)
print(f"QQQ cash-secured 0.20d short put, {idx[0].date()}..{idx[-1].date()}  [all | IS <=2023 | OOS 2024+]")
print(f"  QQQ buy & hold          {stats(qqq)} | {stats(qqq[:'2023-12-31'])} | {stats(qqq['2024-01-01':])}")
modes = {"hold to expiry": (0, 0, "eod"), "take 50% EOD": (1, 0, "eod"), "stop EOD": (0, 1, "eod"),
         "take + stop EOD": (1, 1, "eod"), "take 50% 5m": (1, 0, "5m"), "stop 5m": (0, 1, "5m"), "take + stop 5m": (1, 1, "5m")}
for dte in (7, 14, 30, 45):
    for name, v in modes.items():
        eq, n, nt, ns, m, nf = run(dte, *v)
        print(f"  {dte:2d} DTE {name:16s} {stats(eq)} | {stats(eq[:'2023-12-31'])} | {stats(eq['2024-01-01':])} | "
              f"puts {n} takes {nt} stops {ns} missing {m} no5m {nf}", flush=True)
