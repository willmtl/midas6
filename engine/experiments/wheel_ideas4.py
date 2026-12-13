"""Oversold put on the final wheel (QQQ, 0.20-delta 7-day puts, 0.50 calls, down+intra, earnings skip), $208,623: the
option zoo (option_zoo.py) found the sold put earns ~3x its usual on RSI14 < 40 days. On those signal days the put gets
a higher delta, or more contracts (margin), or ignores the earnings skip.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_ideas4.py"""
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623   # 300k CAD in USD on 2026-12-11
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
S = bt.t['QQQ'].close; os_ = ind.rsi(S, 14) < 40
print('RSI14 < 40 on %.1f%% of sessions' % (os_.mean() * 100))
W = lambda **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, 'puts': ~blk, **k})[0]
V = {'final wheel': {}}
V |= {f'put delta {p} when RSI14 < 40': dict(pd_=pd.Series(0.20, S.index).mask(os_, p)) for p in (0.30, 0.40, 0.50)}
V |= {f'lev {l} when RSI14 < 40': dict(lev=pd.Series(1.0, S.index).mask(os_, l)) for l in (1.2, 1.5)}
V['put even in the earnings window when RSI14 < 40'] = dict(puts=~blk | os_)
V['put delta 0.50 + lev 1.2 when RSI14 < 40'] = dict(pd_=pd.Series(0.20, S.index).mask(os_, 0.50), lev=pd.Series(1.0, S.index).mask(os_, 1.2))
res = {}
for k, kw in V.items():
    s = stats(W(**kw)); res[k] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100)
print(pd.DataFrame(res).T.round(2).to_string())
