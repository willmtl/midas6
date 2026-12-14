"""Final QQQ wheel with limit-order fills: `fill` = share of the bid-ask spread won when selling and when buying back
on a roll (0 = the backtest's bid/ask fills, 0.5 = mid). Also the result in CAD (USD equity x USD/CAD, FRED DEXCAUS)
vs USD, since the account is funded in CAD.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_fill.py"""
import dataclasses
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623   # 300k CAD in USD on 2026-12-11
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
W = lambda **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, 'puts': ~blk, **k})[0]
f = lambda s: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100)
res = {}
for x in (0.0, 0.1, 0.25, 0.5):
    e = W(fill=x); res[f'fill {x:.0%} of the spread'] = f(stats(e))
    if x == 0.0:
        fx = data.fred("DEXCAUS").reindex(e.index, method="ffill")
        res['fill 0%, in CAD'] = f(stats(e * fx)); res['QQQ buy-hold, USD'] = f(stats(bt.t['QQQ'].bars.adj_close.reindex(e.index)))
print(pd.DataFrame(res).T.round(2).to_string())
