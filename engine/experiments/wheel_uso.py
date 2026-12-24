"""Final wheel (down+intra calls, roll, 0.20 put, 7 DTE, 0.50 call) on USO vs QQQ, same window, with and without the
mega-cap earnings skip (irrelevant to oil but part of the live rules), plus a 30 DTE variant.
Starts 2020-06 after USO's 1:8 reverse split (2020-04-29): it leaves an odd lot (<100 shares) the wheel can't call, so it idles.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_uso.py"""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.income_etfs import total_return

CAP, START = 208623, '2020-06-01'
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'USO')), START)
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
row = lambda e: (lambda s, s2: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c21=s2['cagr'] * 100,
                                    shp21=s2['sharpe'], dd21=s2['max_dd'] * 100, end=e.iloc[-1] / e.iloc[0] * CAP))(stats(e), stats(e['2020-12-31':]))
res = {}
for tk in ('QQQ', 'USO'):
    for dte in (7, 30):
        for skip in (True, False):
            e, log = wheel(bt, tk, rules(bt, tk)['down+intra'], True, pd_=0.20, dte=dte, exp_same=True, cd=0.5, cap=CAP, puts=~blk if skip else None)
            res[(tk, f'{dte}d ' + ('earnings skip' if skip else 'no skip'))] = row(e)
    res[(tk, 'buy-hold')] = row(total_return(tk, '2020-01-01')[0].reindex(bt.sessions).dropna())   # ind.adj is split-only: no dividends
print(pd.DataFrame(res).T.round(2).to_string())
