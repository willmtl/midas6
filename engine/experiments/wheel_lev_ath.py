"""Leverage only when QQQ is far below its all-time high (the user's idea: margin only after a ~30% fall), on the final
wheel, against constant leverage with the same average (frontier interpolated, as in wheel_margin.py)."""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
            puts=~pd.Series(earnings_block(bt.sessions), sess))
f = lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}"
run = lambda **v: wheel(bt, 'QQQ', **(base | v))[0].reindex(sess).ffill()
a0 = bt.t['QQQ'].ind.adj
ath = (a0 / a0.cummax() - 1).reindex(sess).ffill()            # full history, so the Feb 2020 peak counts
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd;  frontier = constant lev at the same average')
K = {}
for L in (1.0, 1.1, 1.2, 1.3, 1.5, 2.0):
    e = run(lev=L); K[L] = stats(e)
    print(f"{f'constant {L:.1f}x':30s} avg {L:.2f}x {f(K[L])} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}")
fr = lambda a, k: np.interp(a, sorted(K), [K[x][k] for x in sorted(K)])
for x in (0.10, 0.20, 0.25, 0.30):
    for L in (1.5, 2.0):
        lev = pd.Series(np.where(ath <= -x, L, 1.0), sess)
        e = run(lev=lev); s = stats(e); a = lev.mean()
        print(f"{f'{L}x when >= {x:.0%} below ATH':30s} days {(ath <= -x).mean():5.1%} avg {a:.2f}x {f(s)} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}"
              f" | frontier {fr(a, 'cagr') * 100:6.2f} / {fr(a, 'sharpe'):.2f} / {fr(a, 'max_dd') * 100:6.2f}")
