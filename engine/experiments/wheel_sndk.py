"""Final wheel (down+intra calls, roll, 0.20 put, 7 DTE, 0.50 call, mega-cap earnings skip) on SNDK vs QQQ, same window.
SNDK = new SanDisk (WDC spin-off), trading from 2025-02-24, so the window is short.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_sndk.py"""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP, START = 208623, '2025-03-03'
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'SNDK')), START)
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
res = {}
for tk in ('QQQ', 'SNDK'):
    for skip in (True, False):
        e, log = wheel(bt, tk, rules(bt, tk)['down+intra'], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~blk if skip else None)
        s = stats(e); res[(tk, 'earnings skip' if skip else 'no skip')] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100,
                                                                              c2025=s.get('cagr 2023+', float('nan')) * 100, end=e.iloc[-1])
    bh = bt.t[tk].ind.adj.reindex(bt.sessions).dropna(); s = stats(bh)
    res[(tk, 'buy-hold')] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, end=CAP * bh.iloc[-1] / bh.iloc[0])
print(pd.DataFrame(res).T.drop(columns='c2025').round(2).to_string())
