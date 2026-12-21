"""Final wheel with put leverage set by QQQ 20-day realized vol vs its expanding median (lev = ratio or 1/ratio, clipped),
against constant leverage with the same average (frontier interpolated, as in wheel_lev_ath.py). The held-spread study
found sizing up in high vol helped that spread; this asks the same of the wheel's own puts."""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice(sess[sess < '2024'][-1], None)   # OOS from the 2023 year-end close
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
            puts=~pd.Series(earnings_block(bt.sessions), sess))
f = lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}"
run = lambda **v: wheel(bt, 'QQQ', **(base | v))[0].reindex(sess).ffill()
a0 = bt.t['QQQ'].ind.adj
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd;  frontier = constant lev at the same average')
K = {}
for L in (1.0, 1.1, 1.2, 1.3, 1.5, 2.0):
    e = run(lev=L); K[L] = stats(e)
    print(f"{f'constant {L:.1f}x':30s} avg {L:.2f}x {f(K[L])} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}")
fr = lambda a, k: np.interp(a, sorted(K), [K[x][k] for x in sorted(K)])
rv = a0.pct_change().rolling(20).std()
r = (rv / rv.expanding(60).median()).reindex(sess).ffill().fillna(1)   # expanding median: no look-ahead
for name, x in (('high vol more', r), ('low vol more', 1 / r)):
    for lo, hi in ((1.0, 1.5), (0.75, 1.5), (1.0, 2.0)):
        lev = x.clip(lo, hi); e = run(lev=lev); s = stats(e); a = lev.mean()
        print(f"{f'{name} {lo}-{hi}x':30s} avg {a:.2f}x {f(s)} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}"
              f" | frontier {fr(a, 'cagr') * 100:6.2f} / {fr(a, 'sharpe'):.2f} / {fr(a, 'max_dd') * 100:6.2f}", flush=True)
