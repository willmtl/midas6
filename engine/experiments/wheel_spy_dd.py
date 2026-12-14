"""SPY wheel (wheel_ideas baseline) with its DD score measured against another benchmark: vs SPY itself it is always 0.
'own' = SPY's absolute DD score with its RSI and signal rebuilt from it (wheel_ideas only swapped isortino).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_spy_dd.py"""
import dataclasses
import pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats

CAP = 208623   # same start as wheel_ideas (300k CAD)
COLS = ['isortino', 'isortino_sig', 'isortino_rsi', 'isortino_rsi_sig']
cfg = Config()
bt = Backtest(dataclasses.replace(cfg, universe=('SPY', 'QQQ')), '2020-03-02')
x0 = bt.t['SPY'].ind.copy()
spy = data.bars('SPY', start='2016-12-01').adj_close
res = {}
for b in ('own', 'QQQ', 'RSP', 'IWM', 'ACWI', 'TLT'):
    if b == 'own':
        s = x0.dd_stock; r = ind.rsi(s, cfg.stock.rsi_len)
        new = pd.DataFrame({'isortino': s, 'isortino_sig': ind.ema(s, cfg.stock.signal_ema),
                            'isortino_rsi': r, 'isortino_rsi_sig': ind.ema(r, cfg.stock.rsi_signal_ema)})
    else:
        new = ind.independent(spy, data.bars(b, start='2016-12-01').adj_close, cfg.stock)[COLS]
    bt.t['SPY'].ind = x0.assign(**new.reindex(x0.index)[COLS])
    e, tr = wheel(bt, 'SPY', rules(bt, 'SPY')['down+intra'], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP)
    s = stats(e); acts = pd.Series([t[1] for t in tr]).value_counts()
    res[f'SPY dd vs {b}'] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100,
                                 **{k: acts.get(k, 0) for k in ('sold P', 'sold C', 'assigned', 'called away')})
print(pd.DataFrame(res).T.round(2).to_string())
