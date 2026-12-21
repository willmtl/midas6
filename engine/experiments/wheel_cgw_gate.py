"""Final QQQ wheel with a Campbell, Grossman & Wang 1993 put gate (cgw_volume_reversal.py: QQQ's next day reverses
after high-volume days, r x V slope t -8). No new puts after an up day on high volume (V = log volume minus its trailing
250-day mean, high = above its trailing 252-day median), and the other three day types for comparison. Read at the close.
IS <= 2023, OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_cgw_gate.py"""
import dataclasses
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
t = bt.t['QQQ']
xb = data.bars('QQQ', '2017-01-01')   # warmup: t.bars starts 2019, so V (250d) + its 126-252d median only formed mid-2020 (gate off through COVID)
c, v = xb.adj_close, xb.volume
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **k: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | k))[0].reindex(sess))
lv = np.log(v)
V = lv - lv.rolling(250).mean().shift()
hi = V > V.rolling(252, min_periods=126).median()
r = c.pct_change()
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final':40s} {run()}")
for lab, m in (('up day, high volume', (r > 0) & hi), ('down day, high volume', (r < 0) & hi),
               ('up day, low volume', (r > 0) & ~hi), ('down day, low volume', (r < 0) & ~hi)):
    m = m.reindex(sess).fillna(False).astype(bool)
    print(f"  {'no new puts after ' + lab:40s} {run(puts=~skip & ~m)}   ({m.mean() * 100:.0f}% of days)")
# call side: the day after a high-volume down day bounces (+31 bp on QQQ), so calls sold that day may be the worst ones
cl = base['calls'].reindex(sess).fillna(False).astype(bool)
for lab, m in (('down day, high volume', (r < 0) & hi), ('high volume', hi)):
    m = m.reindex(sess).fillna(False).astype(bool)
    print(f"  {'no new calls after ' + lab:40s} {run(calls=cl & ~m)}   ({(cl & m).mean() * 100:.0f}% of days lose calls)")
    print(f"  {'new calls only after ' + lab:40s} {run(calls=cl & m)}")
# put delta: sell a richer put into the expected bounce after a high-volume down day, 0.20 otherwise
dn = ((r < 0) & hi).reindex(sess).fillna(False).astype(bool)
for dl in (0.30, 0.40, 0.50):
    print(f"  {f'put delta {dl:.2f} after down day, high volume':40s} {run(pd_=pd.Series(np.where(dn, dl, 0.20), sess))}")
