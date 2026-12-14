"""The best QQQ wheel (wheel_ideas baseline: 'down+intra +roll', 7-day, 0.20-delta puts, 0.50-delta calls) on other
large-cap ETFs: XLK (S&P tech, ~70 names), SMH (semis), XLG (S&P top 50), OEF (S&P 100), vs buy-hold. 2020-03 to 2026-12.
  deck-stack exec backend -- env PYTHONPATH=/app [START=2023-06-01] python engine/experiments/wheel_etfs.py [tickers...]"""
import dataclasses, os, sys
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
CAP = 208623   # same start as wheel_ideas (300k CAD)

tks = tuple(sys.argv[1:]) or ('QQQ', 'XLK', 'SMH', 'XLG', 'OEF')
bt = Backtest(dataclasses.replace(Config(), universe=('SPY',) + tks), os.environ.get('START', '2020-03-02'))
res = {}
for tk in tks:
    e = wheel(bt, tk, rules(bt, tk)['down+intra'], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP)[0]
    a = bt.t[tk].ind.adj.reindex(e.index)
    for k, s in (('wheel', stats(e)), ('buy-hold', stats(a / a.iloc[0] * CAP))):
        res[(tk, k)] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100,
                            c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100)
print(pd.DataFrame(res).T.round(2).to_string())
