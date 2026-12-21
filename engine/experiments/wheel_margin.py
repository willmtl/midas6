"""When to sell puts on margin (lev 1.5x cash) instead of 1.0x with the rest in T-bills/SGOV, on the final QQQ wheel.
A timing rule is only worth it if it beats CONSTANT leverage with the same average put size: each rule is compared
with the constant-leverage line interpolated at its average lev (frontier columns). Borrow = T-bills + 1% on assigned
shares beyond cash (wheel default). IS <= 2023, OOS 2024+."""
import dataclasses
import numpy as np
import pandas as pd
from engine import data, indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
qa = bt.t['QQQ'].ind.adj   # full history: the 200d SMA and 52w high warm up before the sample (wheel_lev_ath)
q = qa.reindex(sess).ffill()
vix = data.fred('VIXCLS').reindex(sess).ffill()
ts = vix / data.fred('VXVCLS').reindex(sess).ffill()
dd52 = (qa / qa.rolling(252, min_periods=20).max() - 1).reindex(sess).ffill()
sma = qa.rolling(200).mean().reindex(sess).ffill()
rv = np.log(qa).diff().rolling(20).std() * 252 ** .5 * 100; rv = rv.reindex(sess).ffill()
C = {'QQQ > 200d SMA': q > sma, 'QQQ < 200d SMA': q < sma,
     'no down+intra signal': ~base['calls'].reindex(sess).fillna(False),
     'VIX > 20': vix > 20, 'VIX < 15': vix < 15, 'VIX 15-25': vix.between(15, 25),
     'VIX/VIX3M < 1 (contango)': ts < 1, 'VIX - RV20 > 5 (rich premium)': vix - rv > 5,
     'QQQ > 10% off 52w high': dd52 < -0.10, 'QQQ within 5% of 52w high': dd52 > -0.05,
     'after a down week (5d < -2%)': q.pct_change(5) < -0.02}
f = lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}"
run = lambda **v: wheel(bt, 'QQQ', **(base | v))[0].reindex(sess)
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd;  frontier = constant lev at the same average')
K = {}
for L in (1.0, 1.1, 1.2, 1.3, 1.4, 1.5):
    e = run(lev=L); K[L] = stats(e)
    print(f"{f'constant {L:.1f}x':38s} avg {L:.2f}x {f(stats(e))} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}")
Ls = sorted(K)
fr = lambda a, k: np.interp(a, Ls, [K[x][k] for x in Ls])
for n, c in C.items():
    c = c.fillna(False).astype(bool)
    a = 1 + 0.5 * c.mean()
    e = run(lev=pd.Series(1.0, sess).where(~c, 1.5)); s = stats(e)
    print(f"{f'1.5x when {n}':38s} avg {a:.2f}x {f(s)} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}"
          f"  | frontier {fr(a, 'cagr') * 100:6.2f} / {fr(a, 'sharpe'):.2f} / {fr(a, 'max_dd') * 100:6.2f}  edge {(s['cagr'] - fr(a, 'cagr')) * 100:+.2f} pt")
