"""Run the best wheel (wheel_ideas baseline) on QQQ or SPY by regime. Both wheels run in full, then each day takes one
curve's return by yesterday's signal. shortcut: no cost for switching (open options are not closed), so this is an
upper bound; build a real switch only if it clearly beats QQQ alone.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_switch.py"""
import dataclasses
import pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats

CAP = 208623   # same start as wheel_ideas (300k CAD)
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
bt.t['SPY'].ind['isortino'] = bt.t['SPY'].ind['dd_stock']   # as wheel_ideas: SPY's DD score vs itself is always 0
W = {tk: wheel(bt, tk, rules(bt, tk)['down+intra'], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP)[0] for tk in ('QQQ', 'SPY')}
r = pd.DataFrame({tk: e.pct_change().fillna(0) for tk, e in W.items()})
q, s = (bt.t[tk].ind.adj for tk in ('QQQ', 'SPY'))   # full history: no warmup inside the window
sig = {   # True = QQQ
    'QQQ always': pd.Series(True, r.index),
    'SPY always': pd.Series(False, r.index),
    'QQQ/SPY 63d momentum': q.pct_change(63) >= s.pct_change(63),
    'QQQ/SPY 126d momentum': q.pct_change(126) >= s.pct_change(126),
    'QQQ above EMA200': q >= ind.ema(q, 200),
    'QQQ drawdown < 10%': q / q.cummax() - 1 > -0.10,
    'QQQ 20d vol <= SPY x 1.4': q.pct_change().rolling(20).std() <= 1.4 * s.pct_change().rolling(20).std(),
}
res = {}
for k, m in sig.items():
    m = m.shift(1).reindex(r.index).fillna(True).astype(bool)
    st = stats((1 + r.QQQ.where(m, r.SPY)).cumprod() * CAP)
    res[k] = dict(cagr=st['cagr'] * 100, sharpe=st['sharpe'], max_dd=st['max_dd'] * 100,
                  c2020_22=st['cagr 2020-22'] * 100, c2023=st['cagr 2023+'] * 100, pct_qqq=m.mean() * 100, switches=int(m.diff().abs().sum()))
print(pd.DataFrame(res).T.round(2).to_string())
