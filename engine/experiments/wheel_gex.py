"""Dealer GEX (gex_regime.gex_series) as a filter on the final QQQ wheel (down+intra calls, 0.20d 7DTE puts, 0.50 calls,
earnings skip). GEX of session d uses OI at d's open and the chain's close, so it is known at d's close when the wheel
decides; the put fills at the next session. Days without GEX keep the base rule. Columns all | IS <=2023 | OOS 2024+ | 2022.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_gex.py"""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.gex_regime import gex_series

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
ER = ~earnings_block(bt.sessions)
G = {tk: gex_series(bt, tk).reindex(sess) for tk in ('QQQ', 'SPY')}
neg = {tk: (g < 0) for tk, g in G.items()}                                   # NaN -> False: base rule
q1 = G['QQQ'] < G['QQQ'].expanding(60).quantile(0.2).shift(1)                 # bottom quintile, past data only
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
y22 = lambda v: v['2022'].iloc[-1] / v[:'2021'].iloc[-1] * 100 - 100
run = lambda pd_=0.20, puts=ER, **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, pd_, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=puts, **k)[0].reindex(sess).ffill()
V = {'QQQ final wheel': run(),
     '(a) no put when QQQ GEX < 0': run(puts=ER & ~neg['QQQ']),
     '(a) no put when SPY GEX < 0': run(puts=ER & ~neg['SPY']),
     '(b) put 0.10d when GEX < 0': run(pd_=neg['QQQ'].map({True: 0.10, False: 0.20})),
     '(c) put 0.30d when GEX > 0': run(pd_=(G['QQQ'] > 0).map({True: 0.30, False: 0.20})),
     '(d) lev 1.2 when GEX > 0': run(lev=(G['QQQ'] > 0).map({True: 1.2, False: 1.0})),
     '(e) no put in GEX quintile 1': run(puts=ER & ~q1)}
print(f"QQQ GEX < 0 on {neg['QQQ'].mean() * 100:.0f}% of sessions, SPY {neg['SPY'].mean() * 100:.0f}%, quintile 1 {q1.mean() * 100:.0f}%")
print('[all | IS <=2023 | OOS 2024+ | 2022] cagr / sharpe / max dd')
for k, v in V.items(): print(f'{k:30s} {f(v)} | {f(v[IS])} | {f(v[OOS])} | {y22(v):+.1f}')
