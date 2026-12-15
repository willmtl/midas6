"""Reddit day-trading setups on QQQ / SPY 5-minute bars (r/Daytrading, r/FuturesTrading on NQ/ES; the ETFs stand in for
the futures, regular session only). One trade per day at most, 1x, 1 bp a side. Per-trade mean in bp, t, win rate and
the annualised Sharpe of the daily P&L, halves <2021 | 2021+.
 gap fade g  - |open / prior close - 1| > g: fade at the open, out at the prior close (gap filled) or the 15:55 close.
 gap go g    - same gap, with it, out at the close.
 first30     - trade the 09:30-10:00 direction from 10:00 to the close.
 last30 mom  - Gao-Han-Li-Zhou: prior close -> 10:00 sign, held 15:30 -> close.
 lunch fade  - fade the 09:30-12:00 move from 12:00 to the close.
 power hour  - long 15:00 -> close every day; and only when the day is up at 15:00.
 PDH/PDL     - first break of the prior day's high (long) / low (short), entered at the break level, out at the close.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/intraday_reddit.py"""
import numpy as np
import pandas as pd
from engine.experiments.orb import bars5

COST = 1e-4


def setups(g, prev):
    """{setup: return} for one session; prev = (prior close, prior high, prior low)."""
    if len(g) < 70 or g.index[0].strftime('%H:%M') != '09:30':
        return {}
    pc, ph, pl = prev
    o, c = g.open.iloc[0], g.close.iloc[-1]
    at = lambda hm: g.open[g.index.strftime('%H:%M') == hm].iloc[0]
    out, gap = {}, o / pc - 1
    for th in (.0025, .005, .01):
        if abs(gap) > th:
            s = -np.sign(gap)
            hit = (g.high >= pc).any() if s > 0 else (g.low <= pc).any()
            out[f'gap fade {th:.2%}'] = s * ((pc if hit else c) / o - 1)
            out[f'gap go {th:.2%}'] = np.sign(gap) * (c / o - 1)
    t10, t12, t1530, t15 = at('10:00'), at('12:00'), at('15:30'), at('15:00')
    out['first30'] = np.sign(t10 / o - 1) * (c / t10 - 1)
    out['last30 mom'] = np.sign(t10 / pc - 1) * (c / t1530 - 1)
    out['lunch fade'] = -np.sign(t12 / o - 1) * (c / t12 - 1)
    out['power hour'] = c / t15 - 1
    if t15 > pc:
        out['power hour if up'] = c / t15 - 1
    up = g.index[g.high > ph]; dn = g.index[g.low < pl]
    if o < ph and len(up) and (not len(dn) or up[0] < dn[0]):
        out['PDH break'] = c / ph - 1
    elif o > pl and len(dn):
        out['PDL break'] = -(c / pl - 1)
    return {k: v - 2 * COST for k, v in out.items() if np.isfinite(v)}


def line(x, days):
    x = x.dropna()
    daily = x.reindex(days, fill_value=0)
    return (f"n {len(x):4d} {x.mean() * 1e4:+5.1f}bp t {x.mean() / x.std() * np.sqrt(len(x)):+4.1f} "
            f"win {(x > 0).mean() * 100:3.0f}% Shp {daily.mean() / daily.std() * np.sqrt(252):+5.2f}")


for tk in ('QQQ', 'SPY'):
    b = bars5(tk)
    rows, prev = {}, None
    for d, g in b.groupby(b.index.date):
        if prev:
            rows[pd.Timestamp(d)] = setups(g, prev)
        prev = (g.close.iloc[-1], g.high.max(), g.low.min())
    df = pd.DataFrame.from_dict(rows, orient='index')
    a, z = df.index < '2021', df.index >= '2021'
    print(f"\n{tk} {df.index[0].date()}..{df.index[-1].date()}")
    for k in df.columns:
        print(f"  {k:16s} | {line(df[k][a], df.index[a])} | {line(df[k][z], df.index[z])}")
