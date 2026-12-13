"""Final QQQ wheel conditioned on option implied volatility. IV = the ~0.50-delta 7-DTE QQQ put's EOD IV;
rank = its percentile in the past 252 sessions (no look-ahead); vrp = IV / 20d realized vol.
High IV: more delta or contracts; low IV: less delta or no put.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_iv.py"""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623   # 300k CAD in USD on 2026-12-11
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
t = bt.t['QQQ']; S = t.close
iv = pd.Series({d: getattr(pick(t.surface(d, 'P', bt.rate[d]), 0.5, 7, (0.4, 0.6), bt.cfg.costs), 'iv', np.nan) for d in bt.sessions}).ffill()
rank = iv.rolling(252, min_periods=60).rank(pct=True)
vrp = iv / (np.log(S).diff().rolling(20).std() * 252 ** .5)
hi, lo, rich = (rank > 0.7).reindex(S.index, fill_value=False), (rank < 0.3).reindex(S.index, fill_value=False), (vrp > vrp.rolling(252, min_periods=60).median()).reindex(S.index, fill_value=False)
print('IV rank > 0.7 on %.1f%%, < 0.3 on %.1f%%, IV/RV above its 1y median on %.1f%% of sessions' % (hi.mean() * 100, lo.mean() * 100, rich.mean() * 100))
W = lambda **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, 'puts': ~blk, **k})[0]
P = lambda m, x: pd.Series(0.20, S.index).mask(m, x)
L = lambda m, x: pd.Series(1.0, S.index).mask(m, x)
V = {'final wheel': {}}
V |= {f'put delta {p} when IV rank > 0.7': dict(pd_=P(hi, p)) for p in (0.25, 0.30)}
V |= {f'put delta {p} when IV rank < 0.3': dict(pd_=P(lo, p)) for p in (0.10, 0.15)}
V['put delta 0.30 high / 0.15 low'] = dict(pd_=P(hi, 0.30).mask(lo, 0.15))
V |= {f'lev {l} when IV rank > 0.7': dict(lev=L(hi, l)) for l in (1.2, 1.5)}
V['lev 0.5 when IV rank < 0.3'] = dict(lev=L(lo, 0.5))
V['no put when IV rank < 0.3'] = dict(puts=~blk & ~lo)
V['put delta 0.30 when IV/RV rich'] = dict(pd_=P(rich, 0.30))
V['put delta 0.15 when IV/RV cheap'] = dict(pd_=P(~rich, 0.15))
V['lev 1.2 when IV/RV rich'] = dict(lev=L(rich, 1.2))
res = {}
for k, kw in V.items():
    s = stats(W(**kw)); res[k] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100)
print(pd.DataFrame(res).T.round(2).to_string())
