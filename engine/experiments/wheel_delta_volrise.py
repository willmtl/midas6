"""Final QQQ wheel, put delta 0.10 / 0.15 / 0.30 / 0.50 / 0.70 / 1.00 only when vol is clearly RISING (user follow-up 2026-12-16), 0.20 otherwise.
Mirror of wheel_delta_volfall2: A RV20 >= 20% above 10 days ago; B = A and RV5 > RV20; C VXN >= 15% above 10 days ago;
D VXN above its 20-day mean and VIX > VIX3M (backwardation); E Bollinger width >= 20% above 10 days ago.
Edge = CAGR minus constant leverage at the same max DD."""
import dataclasses
import numpy as np
import pandas as pd
import yfinance as yf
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
a = bt.t['QQQ'].ind.adj; ret = a.pct_change()
rv20, rv5 = ret.rolling(20).std(), ret.rolling(5).std()
y = yf.download(['^VXN', '^VIX', '^VIX3M'], start='2019-01-01', auto_adjust=True, progress=False)['Close']
y.index = y.index.tz_localize(None); vxn = y['^VXN']
bw = a.rolling(20).std() / a.rolling(20).mean()
A = rv20 >= 1.2 * rv20.shift(10)
defs = {'A RV20 +20% / 10d': A, 'B A and RV5 > RV20': A & (rv5 > rv20), 'C VXN +15% / 10d': vxn >= 1.15 * vxn.shift(10),
        'D VXN > 20d mean + backwardation': (vxn > vxn.rolling(20).mean()) & (y['^VIX'] > y['^VIX3M']), 'E BB width +20% / 10d': bw >= 1.2 * bw.shift(10)}
K = {L: stats(run(lev=L)) for L in (0.5, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.5, 2.0)}   # below 1x too: deltas 0.10/0.15 have shallower DD (np.interp clamps)
print('constant ' + '  '.join(f"{L}x {f(s)}" for L, s in K.items()), flush=True)
fr = lambda dd: np.interp(-dd, [-K[x]['max_dd'] for x in sorted(K)], [K[x]['cagr'] for x in sorted(K)])
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / dd; edge = CAGR - constant lev at same DD')
for name, m in defs.items():
    m = m.reindex(sess).ffill().fillna(False).astype(bool)
    print(f"{name}: on {m.mean():.0%} of days", flush=True)
    for hi in (0.10, 0.15, 0.30, 0.50, 0.70, 1.00):
        e = run(pd_=pd.Series(np.where(m, hi, 0.20), sess)); s = stats(e)
        print(f"  {hi:.2f} {f(s)} edge {(s['cagr'] - fr(s['max_dd'])) * 100:+.2f} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}", flush=True)
