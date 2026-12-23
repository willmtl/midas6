"""Rotation as a crash brake for the QQQ wheel: sell new puts only while QQQ looks strong in the sector rotation
(QQQ + 11 SPDR sectors). Gates: QQQ's daily Heikin Ashi trend > 0, QQQ in the HA top 3 / top 6, QQQ's DD score vs SPY green,
QQQ's DD vs RSP green. Calls unchanged. Best wheel config (down+intra +roll, 7-day, 0.20 puts, 0.50 calls), 2020-03 on.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_rot_brake.py"""
import dataclasses
import pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats

CAP = 208623   # same start as wheel_ideas (300k CAD)
ETFS = ('QQQ', 'XLK', 'XLF', 'XLE', 'XLV', 'XLY', 'XLP', 'XLI', 'XLU', 'XLB', 'XLRE', 'XLC')
cfg = Config()
B = {k: data.bars(k, start='2016-12-01') for k in ETFS}
adj = lambda b: [b[c] * b.adj_close / b.close for c in ('open', 'high', 'low', 'close')]   # split-adjusted OHLC (adj_close is split-only)
HD = pd.DataFrame({k: ind.weighted_ha(*adj(B[k])) for k in ETFS})
rank = HD.rank(axis=1, ascending=False).QQQ
dd = lambda b: ind.independent(B['QQQ'].adj_close, data.bars(b, start='2016-12-01').adj_close, cfg.stock).isortino > 0
GATES = {'always (base)': None, 'QQQ HA > 0': HD.QQQ > 0, 'QQQ in HA top 3': rank <= 3, 'QQQ in HA top 6': rank <= 6,
         'QQQ DD vs SPY green': dd('SPY'), 'QQQ DD vs RSP green': dd('RSP'), 'HA > 0 or DD vs SPY green': (HD.QQQ > 0) | dd('SPY')}
bt = Backtest(dataclasses.replace(cfg, universe=('SPY', 'QQQ')), '2020-03-02')
res = {}
for k, g in GATES.items():
    e, tr = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=g)
    s = stats(e)
    res[k] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c20_22=s['cagr 2020-22'] * 100,
                  c23=s['cagr 2023+'] * 100, dd_2022=(lambda x: (x / x.cummax() - 1).min())(e[e.index[e.index < '2022'][-1]:'2022']) * 100,   # base at the 2021 year-end close
                  puts_on=100 if g is None else g.reindex(e.index, fill_value=False).mean() * 100)
print(pd.DataFrame(res).T.round(2).to_string())
