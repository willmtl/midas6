# same wheel (7d 0.20 puts, 0.50 calls on down+intra days) on other ETFs with EOD chains, as separate streams beside the live stack.
# Close-based (_run_cached; no 15:50 chains outside QQQ). Then corr with the stack and stack/ETF blends, daily rebalance.
import dataclasses, numpy as np, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
CAP = 422_594
def st(x):
    r = x.pct_change().dropna(); f = lambda r: "%.2f / %.2f / %.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
S = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
sr = S.pct_change().dropna(); print(f"{'stack':10s} {st(S)}")
for tk in ('GLD', 'TLT', 'XLE', 'XLV', 'XLP', 'IWM', 'SPY'):
    try:
        bt = Backtest(dataclasses.replace(Config(), universe=(tk, "QQQ")), "2020-03-02")
        e = WH.wheel(bt, tk, calls=WH.rules(bt, tk)["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, marks=True)[0]
    except Exception as x:
        print(tk, 'failed', repr(x)[:150]); continue
    r = e.pct_change().reindex(sr.index).fillna(0); c = sr.corr(r)
    print(f"{tk:10s} {st(e)}   corr {c:.2f}")
    for w in (.2, .3, .5): print(f"  stack {1-w:.0%} + {tk} {w:.0%}  {st(CAP * (1 + (1 - w) * sr + w * r).cumprod())}")
