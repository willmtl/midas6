"""Final QQQ wheel with a higher put delta while volatility is falling (user idea 2026-12-16). Falling = QQQ RV20 below its
value 5 days ago, or RV5 below RV20. Delta 0.25 / 0.30 when falling, 0.20 otherwise; the reverse (higher delta while vol
rises) as a control. Higher delta adds exposure, so each is compared with constant leverage at the same max DD."""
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
ret = bt.t['QQQ'].ind.adj.pct_change()
rv20, rv5 = ret.rolling(20).std(), ret.rolling(5).std()
K = {L: stats(run(lev=L)) for L in (1.0, 1.1, 1.2, 1.3, 1.5)}
for L, s in K.items():
    print(f"constant {L:.1f}x {f(s)}", flush=True)
fr = lambda dd: np.interp(-dd, [-K[x]['max_dd'] for x in sorted(K)], [K[x]['cagr'] for x in sorted(K)])
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / dd; edge = CAGR - constant lev at same DD')
for sig, fall in (('RV20 < 5d ago', rv20 < rv20.shift(5)), ('RV5 < RV20', rv5 < rv20)):
    fall = fall.reindex(sess).fillna(False)
    print(f"{sig}: falling on {fall.mean():.0%} of days")
    for name, m in (('falling', fall), ('rising (control)', ~fall)):
        for hi in (0.25, 0.30):
            e = run(pd_=pd.Series(np.where(m, hi, 0.20), sess)); s = stats(e)
            print(f"  {name:17s} {hi:.2f} {f(s)} edge {(s['cagr'] - fr(s['max_dd'])) * 100:+.2f} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}", flush=True)
