"""How big a move counts: (a) new puts only on days whose QQQ close-to-close move is in a bucket (incl. flat |move| <
0.25%) or skipping a bucket; (b) the call signal's 'close < open' leg with a minimum size (close < open x (1 - t)),
and (c) its EMA50 / Sortino legs alone. IS <= 2023, OOS 2024+."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.indicators import ema
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2024-01-01', None)
x, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
r1 = x.adj.pct_change().reindex(sess).ffill()
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **k: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | k))[0].reindex(sess))
B = {'down > 1%': r1 < -.01, 'down 0.25-1%': (r1 >= -.01) & (r1 < -.0025), 'flat |move| < 0.25%': r1.abs() <= .0025,
     'up 0.25-1%': (r1 > .0025) & (r1 <= .01), 'up > 1%': r1 > .01}
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final':34s} {run()}")
for k, c in B.items():
    print(f"  {'puts only ' + k:34s} {run(puts=~skip & c)}   ({c.mean() * 100:.0f}% of days)")
for k in ('flat |move| < 0.25%', 'down > 1%', 'up > 1%'):
    print(f"  {'puts except ' + k:34s} {run(puts=~skip & ~B[k])}")
print(f"  {'puts only up days (> 0)':34s} {run(puts=~skip & (r1 > 0))}")
print(f"  {'puts only down days (< 0)':34s} {run(puts=~skip & (r1 < 0))}")
trend = (x.adj < ema(x.adj, 50)) & (x.isortino < 0)
for t in (0.0025, 0.005, 0.01):
    print(f"  {f'calls: close < open by > {t * 100:.2f}%':34s} {run(calls=trend & (x.adj < b.adj_open * (1 - t)))}")
print(f"  {'calls: close < EMA50 & close < open':34s} {run(calls=(x.adj < ema(x.adj, 50)) & (x.adj < b.adj_open))}")
print(f"  {'calls: Sortino < 0 & close < open':34s} {run(calls=(x.isortino < 0) & (x.adj < b.adj_open))}")
