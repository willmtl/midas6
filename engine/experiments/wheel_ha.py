"""HEIKIN ASHI ON QQQ AND THE QQQ WHEEL.
1. QQQ shares long/cash on Heikin Ashi (weighted_ha > 0, daily n 1/3/5/10/20, weekly n 1/2/4/8) vs buy-hold and the
   trend_4way rules, Yahoo 1999+, walk-forward (best parameter by excess Sharpe pre-2016, scored 2016+).
2. The best QQQ wheel (wheel_etfs: 'down+intra' calls, roll, 7-day, 0.20-delta puts, 0.50-delta calls) with HA gates:
   calls on HA red instead of / on top of down+intra, puts only on HA green (or only on HA red), 2020-03 on.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_ha.py"""
import dataclasses
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.trend_4way import RULES, run
from engine.experiments.wheel import wheel, rules, stats
CAP = 208623   # same start as wheel_ideas (300k CAD)

# ---- 1: QQQ shares ----
q = yf.download("QQQ", start="1999-03-10", progress=False, auto_adjust=True).droplevel(1, axis=1)
irx = yf.download("^IRX", start="1999-01-01", progress=False)["Close"].squeeze()
cash = (irx.reindex(q.index).ffill() / 100 / 252).fillna(0)
c, o, h, l = q.Close, q.Open, q.High, q.Low
sh = lambda r: (lambda e: e.mean() / e.std() * np.sqrt(252))((r - cash.reindex(r.index)).dropna())
mdd = lambda r: ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100   # base 1.0: day one counts
ha = {**{f"d{n}": (lambda c, n=n: ind.weighted_ha(o, h, l, c, n) > 0) for n in (1, 3, 5, 10, 20)},
      **{f"w{n}": (lambda c, n=n: ind.weekly_ha(o, h, l, c, n) > 0) for n in (1, 2, 4, 8)}}
pre, post = slice("2000-03-01", "2015-12-31"), slice("2016-01-01", None)
bh = c.pct_change().fillna(0)
rows = [dict(ind="BUYHOLD", p="-", pre_sh=sh(bh[pre]), post_sh=sh(bh[post]), post_mdd=mdd(bh[post]), full_mdd=mdd(bh[pre.start:]))]
for name, grid in {**RULES, "HEIKIN_ASHI": ha}.items():
    res = {p: run(c, cash, f(c))[0] for p, f in grid.items()}
    best = max(res, key=lambda p: sh(res[p][pre]))
    r = res[best]
    rows.append(dict(ind=name, p=best, pre_sh=sh(r[pre]), post_sh=sh(r[post]), post_mdd=mdd(r[post]),
                     full_mdd=mdd(r[pre.start:]), grid_med_post=np.median([sh(v[post]) for v in res.values()])))
print("== 1  QQQ shares long/cash, excess Sharpe, best parameter pre-2016 ==")
print(pd.DataFrame(rows).to_string(index=False, float_format=lambda v: f"{v:.2f}"))
print("HA grid post-2016:", {p: round(sh(run(c, cash, f(c))[0][post]), 2) for p, f in ha.items()})

# ---- 2: QQQ wheel ----
bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
x, b = bt.t["QQQ"].ind, bt.t["QQQ"].bars
base = rules(bt, "QQQ")["down+intra"]
green = {f"d{n}": ind.weighted_ha(b.adj_open, b.adj_high, b.adj_low, x.adj, n) > 0 for n in (3, 10)}
green |= {f"w{n}": ind.weekly_ha(b.adj_open, b.adj_high, b.adj_low, x.adj, n) > 0 for n in (1, 2, 3, 4, 6, 8)}
runs = {"base (down+intra)": dict(calls=base)}
for k, g in green.items():
    runs |= {f"calls HA {k} red": dict(calls=~g), f"calls down+intra & HA {k} red": dict(calls=base & ~g),
             f"calls down+intra | HA {k} red": dict(calls=base | ~g),
             f"puts HA {k} green": dict(calls=base, puts=g), f"puts HA {k} red": dict(calls=base, puts=~g)}
res = {}
for name, kw in runs.items():
    e = wheel(bt, "QQQ", kw["calls"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=kw.get("puts"))[0]
    s = stats(e)
    res[name] = dict(cagr=s["cagr"] * 100, sharpe=s["sharpe"], max_dd=s["max_dd"] * 100,
                     c2020_22=s["cagr 2020-22"] * 100, c2023=s["cagr 2023+"] * 100)
a = x.adj.reindex(e.index)
s = stats(a / a.iloc[0] * CAP)
res["QQQ buy-hold"] = dict(cagr=s["cagr"] * 100, sharpe=s["sharpe"], max_dd=s["max_dd"] * 100,
                           c2020_22=s["cagr 2020-22"] * 100, c2023=s["cagr 2023+"] * 100)
print("\n== 2  QQQ wheel with Heikin Ashi gates, 2020-03 on ==")
print(pd.DataFrame(res).T.round(2).to_string())

# ---- 3: weekly-red put gate levered up to the base's drawdown (margin at T-bill + 1%) ----
print("\n== 3  puts on weekly HA red, levered (lev x cash on puts) ==")
res = {}
for n in (4, 6):
    for lev in (1.25, 1.5):
        e = wheel(bt, "QQQ", base, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~green[f"w{n}"], lev=lev)[0]
        s = stats(e)
        res[f"puts HA w{n} red, lev {lev}"] = dict(cagr=s["cagr"] * 100, sharpe=s["sharpe"], max_dd=s["max_dd"] * 100,
                                                  c2020_22=s["cagr 2020-22"] * 100, c2023=s["cagr 2023+"] * 100)
print(pd.DataFrame(res).T.round(2).to_string())
