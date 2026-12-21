"""Ways to put the timing levers on the final QQQ wheel, Sharpe first. Signals from wheel_combo_lev.py; put/call dropped
(shift placebo: noise, wheel_lev_placebo.py). Put sizing = hi when the signal is on, lo when off, so some variants cut
leverage on off days instead of adding it on on days. Also the September effect (september_effect.py: worst month in
every period since 1927) as a put cut. Compared with constant leverage at the same signal-day average (frontier).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_lever_apply.py"""
import dataclasses
import json
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~earnings_block(bt.sessions))
f0 = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
rrp = f0('RRPONTSYD').reindex(f0('WALCL').index, method='ffill').fillna(0) * 1000
liq = np.log((f0('WALCL') - f0('WTREGEN') - rrp).dropna())
liq.index = liq.index + pd.Timedelta(days=2)   # Wednesday level known Friday
d4, d13 = liq.diff(4), liq.diff(13)
from engine import data
q = data.bars('QQQ', '2016-01-01').adj_close
h = data.bars('HYG', '2016-01-01').adj_close.reindex(q.index).ffill()
vix = pd.read_csv('engine/.cache/fred/VIXCLS.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna().reindex(q.index).ffill()
st = (q.pct_change(3) < -0.03) & ((h.pct_change(3) < -0.01) | (vix.pct_change(3) > 0.25))
tv = lambda s: pd.DataFrame(json.load(open(f'engine/.cache/tv/{s}_D.json'))['bars']).set_index('date').close.rename(index=pd.Timestamp).reindex(sess).ffill()
z = lambda s: (s - s.shift(1).rolling(60).mean()) / s.shift(1).rolling(60).std()
on = lambda c: c.reindex(sess, method='ffill').fillna(False).astype(int)
V = pd.DataFrame({'liq': on(d4 > d4.expanding(52).median()), 'stress': on(st.astype(float).rolling(5, min_periods=1).max().astype(bool)),
                  'pcr': on(z(tv('USI_PCC').rolling(5).mean()) > 1)})
print('signal overlap (share of days on):', V.mean().round(2).to_dict(), 'corr:', V.corr().round(2).values.tolist())
n = V.sum(1)
sep = pd.Series(sess.month == 9, sess)
C = {'liq or stress': (V.liq + V.stress) >= 1, 'liq and stress': (V.liq + V.stress) == 2, 'at least 2 of 3': n >= 2,
     'stress only': V.stress > 0, 'not September': ~sep}
f = lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}"
run = lambda **v: wheel(bt, 'QQQ', **(base | v))[0].reindex(sess)
K = {L: stats(run(lev=L)) for L in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4, 1.5)}
Ls = sorted(K)
for L in Ls:
    print(f"{f'constant {L:.1f}x':34s} {f(K[L])}")
fr = lambda a, k: np.interp(a, Ls, [K[x][k] for x in Ls])
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd vs frontier at the same average')
for lab, c in C.items():
    for lo, hi in ((1.0, 1.5), (1.0, 1.25), (0.7, 1.0), (0.5, 1.0), (0.8, 1.2), (0.7, 1.3)):
        lv = pd.Series(lo, sess).where(~c, hi)
        e = run(lev=lv); s = stats(e); a = lv.mean()
        print(f"{f'{lab} on {hi}x off {lo}x':34s} avg {a:.2f}x {f(s)} | {f(stats(e[IS]))} | {f(stats(e[OOS]))}"
              f"  | frontier {fr(a, 'cagr') * 100:6.2f} / {fr(a, 'sharpe'):.2f}  edge {(s['cagr'] - fr(a, 'cagr')) * 100:+.2f} pt Sharpe {s['sharpe'] - fr(a, 'sharpe'):+.2f}")
