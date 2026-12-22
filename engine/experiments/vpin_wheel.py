"""VPIN flow toxicity (Easley, Lopez de Prado & O'Hara 2012, "Flow Toxicity and Liquidity in a High-Frequency World")
on QQQ 5-minute bars 2017-2026, then as a put gate on the final wheel.
Bulk volume classification: each bar's buy volume = volume * Phi(bar log return / sigma), sigma = std of the prior 780
bars' returns (~10 sessions). Volume buckets of 1/50 of the prior 20 sessions' mean daily volume (bars kept whole);
bucket imbalance = |buy - sell| / volume; VPIN = mean of the last 50 buckets, read at each session close, then ranked
against its own past 252 sessions (CDF, as in the paper).
1. Quintiles of the VPIN rank: next 5 sessions' mean |daily return| (the paper: VPIN forecasts volatility) and return.
2. Final wheel, new puts only when VPIN rank < 0.8 (skip toxic days) / < 0.5, and the opposite sides. IS <= 2023.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/vpin_wheel.py"""
import dataclasses
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from math import erf
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block


def load(d):
    try:
        b = data.bars_5m('QQQ', d.strftime('%Y-%m-%d'))
    except Exception:
        return None
    return b.assign(d=d) if len(b) >= 70 and b.volume.sum() > 0 else None


days = data.bars('QQQ', '2017-01-01').index
with ThreadPoolExecutor(8) as ex:
    B = pd.concat([x for x in ex.map(load, days) if x is not None])
lr = np.log(B.close).diff()
sig = lr.rolling(780).std().shift()
vb = B.volume * (lr / sig).map(lambda z: .5 * (1 + erf(z / 2 ** .5)))
dv = B.groupby('d').volume.sum()
size = (dv.rolling(20).mean().shift() / 50).reindex(B.d).values
bid = np.floor(np.nancumsum(B.volume.values / size))   # bucket id; NaN-size warm-up bars fall in bucket 0
g = pd.DataFrame({'b': bid, 'v': B.volume.values, 'vb': vb.values, 'd': B.d.values}).dropna()
k = g.groupby('b').agg(v=('v', 'sum'), vb=('vb', 'sum'), d=('d', 'last'))
k = k.iloc[1:]
vpin = (2 * k.vb - k.v).abs().div(k.v).rolling(50).mean()
V = vpin.groupby(k.d).last().dropna()
rank = V.rolling(252, min_periods=126).apply(lambda s: (s[:-1] < s[-1]).mean(), raw=True)

c = data.bars('QQQ', '2016-01-01').adj_close
r = c.pct_change()
fv = r.abs().rolling(5).mean().shift(-5).reindex(rank.index) * 100
fr = (c.shift(-5) / c - 1).reindex(rank.index) * 100
q = pd.qcut(rank, 5, labels=False)
print(f"VPIN days {len(V)} ({V.index[0]:%Y-%m-%d}..), mean {V.mean():.3f}; rank known {rank.notna().sum()}")
print("VPIN rank quintile: next-5d mean |ret| %, next-5d ret % (all, every 5th day)")
for i in range(5):
    m = q == i
    print(f"  Q{i + 1}: |ret| {fv[m].mean():.3f}  ret {fr[m].mean():+.3f} (n {m.sum()}) | non-overlap {fr[m].iloc[::5].mean():+.3f}")
print(f"  corr(rank, next |ret|) {rank.corr(fv):+.3f}; corr(today |ret|, next |ret|) {(r.abs() * 100).reindex(rank.index).corr(fv):+.3f}")

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **kw: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | kw))[0].reindex(sess))
rk = rank.reindex(sess)
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final':34s} {run()}")
for th in (0.8, 0.5):
    lo, hi = (rk < th) | rk.isna(), (rk >= th) | rk.isna()
    print(f"  {f'puts only VPIN rank < {th}':34s} {run(puts=~skip & lo)}   ({(rk < th).mean() * 100:.0f}% of days)")
    print(f"  {f'puts only VPIN rank >= {th}':34s} {run(puts=~skip & hi)}")
