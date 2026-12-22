"""Two ideas on the final wheel (QQQ, 7-day, 0.20-delta puts, 0.50-delta calls on down+intra, +roll, exp_same,
mega-cap earnings skip, live tighter-spread tie rule, mid fills), 2020-03 to 2026-12:
  partial roll (PART): a +roll buys back only round(PART x n) of the put lots (at least 1); the rest is held to its own
    expiry and settled there (assignment adds shares). The replacement put is sized on cash minus the held strike notional.
  backspread / protective (wing = (frac, days, mode)): a new put also buys same-expiry long puts, held to expiry at
    expiry. "back": 2 puts per short at the strike nearest (1 - frac) x the short strike. "prot": 1 put per short at
    the strike (<= the short strike) whose price is nearest the cost of those 2 (same budget). days: a bool Series, or
    "roll" = only the put sold right after a +roll buy-back. Longs bought at mid (fill 0.5) like the short, settled at
    intrinsic at expiry, marked daily at their bid (intrinsic when no quote). Two short marks: intrinsic (as the base
    wheel) and ask (marks=True). Walk-forward: each year from 2021 the variant (or no hedge) with the best Sharpe on all
    earlier days, applied that year; the OOS years chained vs no hedge.
  deck-stack exec backend -- python -m engine.experiments.wheel_partial_backspread
"""
import dataclasses
import inspect

import numpy as np
import pandas as pd

from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.experiments.wheel_earn_weight import walk
from engine.live.tiebreak import spread, tied

PART = None
SRC = inspect.getsource(WH.wheel)
REP = [
    ("cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0",
     "cash, sh, short, eq, log, basis, long, cool = cap, 0, None, {}, [], 0, None, 0; held, lg = [], []"),
    ("for o in (short, long):", "for o in (short, long, *held, *lg):"),
    ('''            cash += max(long["strike"] - S[d], 0) * 100 * long["n"]; long = None\n''',
     '''            cash += max(long["strike"] - S[d], 0) * 100 * long["n"]; long = None
        for h in [h for h in lg if d >= h["exp_s"]]:
            lg.remove(h); cash += max(h["strike"] - S[d], 0) * 100 * h["n"]
        for h in [h for h in held if d >= h["exp_s"]]:              # held part of a partial roll: settle at its expiry
            held.remove(h)
            if S[d] < h["strike"]:
                cash -= h["strike"] * 100 * h["n"]; sh += 100 * h["n"]; basis = h["strike"] - h["bid"]; log.append((d, "assigned held"))
'''),
    ('''cash -= (qf.ask - fill * (qf.ask - qf.bid)) * 100 * short["n"]; rx = short["expiration"]; short = None''',
     '''nr = short["n"] if PART is None else min(short["n"], max(1, round(PART * short["n"])))
                    cash -= (qf.ask - fill * (qf.ask - qf.bid)) * 100 * nr; held += [dict(short, n=short["n"] - nr)] if nr < short["n"] else []; rx = short["expiration"]; short = None'''),
    ("lev) * cash // (row.strike * 100))", "lev) * (cash - sum(h['strike'] * 100 * h['n'] for h in held)) // (row.strike * 100)); n = max(n, 0)"),
    ('right == "P" and wing and wing[1].get(d, False)', 'right == "P" and wing and (rx is not None if isinstance(wing[1], str) else wing[1].get(d, False))'),
    ('''                            w = w.iloc[(w.strike - (1 - wing[0]) * row.strike).abs().argmin()]
                            if long:                                 # a roll left the old wing open: cash it at intrinsic (shortcut: no bid)
                                cash += max(long["strike"] - S[f], 0) * 100 * long["n"]
                            cash -= w.ask * 100 * n; long = dict(strike=w.strike, n=n, exp_s=short["exp_s"])''',
     '''                            px = lambda r: r.ask - fill * (r.ask - r.bid)
                            w = w[np.isfinite(w.ask) & (w.ask > 0)]
                            w0 = w.iloc[(w.strike - (1 - wing[0]) * row.strike).abs().argmin()]; m = 2
                            if wing[2] == "prot":
                                c = w[w.strike <= row.strike]; w0 = c.iloc[(px(c) - 2 * px(w0)).abs().argmin()]; m = 1
                            cash -= px(w0) * 100 * n * m; lg.append(dict(strike=w0.strike, n=n * m, exp_s=short["exp_s"], right="P", expiration=w0.expiration)); log.append((f, "wing", w0.strike))'''),
    ('''* 100 * long["n"] if long else 0)\n''',
     '''* 100 * long["n"] if long else 0) - sum(max(h["strike"] - S[d], 0) * 100 * h["n"] for h in held) + sum(lmark(t, bt, d, h, S[d]) * 100 * h["n"] for h in lg)\n'''),
]
for a, b in REP:
    assert SRC.count(a) == 1, a
    SRC = SRC.replace(a, b)
exec(SRC, WH.__dict__)


def lmark(t, bt, d, h, s):
    """Long put mark: its bid, intrinsic when there is no quote."""
    q = WH.quote(t, bt, d, h) if d not in t.splits else None
    return q.bid if q is not None and np.isfinite(q.bid) else max(h["strike"] - s, 0)


WH.lmark = lmark


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    x = bt.t["QQQ"].ind.adj
    rv = x.pct_change().rolling(20).std(); hv = rv > rv.rolling(252).median()
    allp = pd.Series(True, x.index)
    wings = [(f"{mode} {fr:g} {nm}", None, (fr, days, mode), 1e6) for nm, days in (("all", allp), ("roll", "roll"), ("hivol", hv))
         for fr in (0.03, 0.05, 0.08) for mode in ("back", "prot")]
    for marks in (False, True):
        runs = [("no hedge", None, None, 1e6)] + wings + ([] if marks else [("base cap 208623", None, None, 208623)] +
                [(f"partial {p:.2f} cap {c:g}", p, None, c) for c in (1e6, 208623) for p in (2 / 3, 1 / 2, 1 / 3)])
        print(f"short marked at {'ask' if marks else 'intrinsic'}, longs at bid")
        curves = book(bt, call, blk, runs, marks)
        oos, picks = walk({k: curves[k] for k in ["no hedge"] + [w[0] for w in wings]})
        b0 = curves["no hedge"]
        b0 = b0[b0.index[b0.index < oos.index[0]][-1]:]
        e = (1 + oos).cumprod().reindex(b0.index).fillna(1.0)
        d = oos - b0.pct_change().reindex(oos.index)
        fmt = lambda s: " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items())
        print("walk-forward:", "; ".join(picks))
        print(f"  OOS chained 2021+ {fmt(WH.stats(e))}\n  no hedge same days {fmt(WH.stats(b0))}\n"
              f"  diff {d.mean()*252*100:+.2f}%/yr t {d.mean()/d.std()*len(d)**.5:+.2f}", flush=True)


def book(bt, call, blk, runs, marks):
    curves = {}
    print(f"{'run':28s} {'CAGR':>6s} {'Shp':>5s} {'DD':>6s} {'20-22':>6s} {'23+':>6s} {'Mar20':>6s} {'2022':>6s} assigned wings")
    for name, p, wing, cap in runs:
        WH.PART = p
        e, log = WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=cap, puts=~blk, fill=0.5, wing=wing, marks=marks)
        curves[name] = e
        s = WH.stats(e)
        mar20 = e[:"2020-03-31"].iloc[-1] / e.iloc[0] - 1
        y22 = e["2022"].iloc[-1] / e[:"2021"].iloc[-1] - 1
        na = sum(l[1] in ("assigned", "assigned held") for l in log)
        print(f"{name:28s} {s['cagr'] * 100:6.2f} {s['sharpe']:5.2f} {s['max_dd'] * 100:6.2f} {s['cagr 2020-22'] * 100:6.2f} "
              f"{s['cagr 2023+'] * 100:6.2f} {mar20 * 100:6.2f} {y22 * 100:6.2f} {na:8d} {sum(l[1] == 'wing' for l in log):5d}", flush=True)
    return curves


if __name__ == "__main__":
    main()
