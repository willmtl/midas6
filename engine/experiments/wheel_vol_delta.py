"""Final QQQ wheel, (a) put delta by volatility state: QQQ 20-day realized vol, VIX / realized vol (variance premium),
VVIX; top / bottom 20% by expanding past quantiles -> 0.15 / 0.25; (b) call delta (default 0.50) by the sale day's or
5-day move. IS <= 2023, OOS 2024+."""
import dataclasses
import numpy as np
import pandas as pd
import yfinance as yf
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
adj = bt.t['QQQ'].ind.adj
y = yf.download(['^VIX', '^VVIX'], start='2015-01-01', auto_adjust=True, progress=False)['Close']
y.index = y.index.tz_localize(None)
rv = np.log(adj).diff().rolling(20).std() * np.sqrt(252) * 100
x = {'realized vol 20d': rv, 'VIX / realized vol': (y['^VIX'].reindex(adj.index).ffill() / rv), 'VVIX': y['^VVIX']}
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **k: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | k))[0].reindex(sess))
d0 = pd.Series(0.20, sess)
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final':30s} {run()}")
for k, s in x.items():
    lo, hi = (s.expanding(252).quantile(p).shift(1).reindex(sess).ffill() for p in (.2, .8)); v = s.reindex(sess).ffill()
    print(f"{k}: today {v.iloc[-1]:.2f}, bottom 20% < {lo.iloc[-1]:.2f}, top 20% > {hi.iloc[-1]:.2f}")
    for lab, c, dl in (('top 20% -> 0.15', v > hi, .15), ('top 20% -> 0.25', v > hi, .25), ('bottom 20% -> 0.15', v < lo, .15), ('bottom 20% -> 0.25', v < lo, .25)):
        print(f"  {'put ' + lab:30s} {run(pd_=d0.where(~c, dl))}")
r1, r5 = (adj.pct_change(n).reindex(sess).ffill() for n in (1, 5))
c0 = pd.Series(0.50, sess)
print('call delta (put fixed 0.20)')
for lab, c in (('day < -1%', r1 < -.01), ('5d < -3%', r5 < -.03), ('day > +1%', r1 > .01), ('5d > +3%', r5 > .03)):
    for dl in (0.30, 0.70):
        print(f"  {f'call {lab} -> {dl:.2f}':30s} {run(cd=c0.where(~c, dl))}")
