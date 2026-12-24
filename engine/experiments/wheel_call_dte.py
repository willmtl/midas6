"""Final wheel calls (QQQ, 0.50-delta, down+intra signal): shorter calls (`cdte` 3-5 calendar days, puts stay 7) and
cancelling a queued call when QQQ is back above its 50-day EMA (or the whole signal has cleared) at the fill close.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_call_dte.py"""
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623   # 300k CAD in USD on 2026-12-11
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
sig = rules(bt, 'QQQ')['down+intra']
x = bt.t['QQQ'].ind
up = (x.adj > ind.ema(x.adj, 50)).reindex(sig.index, fill_value=False)
# the call fills at the next close: cancel it when that close has QQQ back above EMA50 / the signal already off
nxt = lambda b: b.shift(-1, fill_value=False).astype(bool)
# ccancel (not a sig mask): a call filled at the same close (after an expiry, exp_same) cannot see the next close
C = {'signal': None, 'cancel if above EMA50 at fill': nxt(up), 'cancel if signal cleared at fill': ~nxt(sig)}
W = lambda calls, **k: wheel(bt, 'QQQ', calls, True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, 'puts': ~blk, **k})
V = {f'{c}, calls {n or 7} days': (sig, dict(cdte=n, ccancel=C[c])) for c in C for n in (None, 3, 4, 5)}
res = {}
for k, (c, r) in V.items():
    e, log = W(c, **r); s = stats(e)
    res[k] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100,
                  calls=sum(x[1] == 'sold C' for x in log), called=sum(x[1] == 'called away' for x in log), assigned=sum(x[1] == 'assigned' for x in log))
print(pd.DataFrame(res).T.round(2).to_string())
