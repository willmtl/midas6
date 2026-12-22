"""Combination of the three CAGR-only put-leverage switches (Rapach, Strauss & Zhou 2010 RFS: averaging individually noisy
predictors beats each one; here as votes). Signals as in wheel_liq_lev.py (net liquidity 4-week change > expanding median),
wheel_stress_rev.py (5 sessions after a QQQ/HYG/VIX stress day) and wheel_pcr_lev.py (Cboe total put/call 5-day z > 1). Final
QQQ wheel puts 1.5x when any / at least 2 / all 3 agree; frontier = constant leverage at the same average. Each alone had
Sharpe ~1.70-1.78 vs the frontier ~1.81.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_combo_lev.py"""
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
IS, OOS = slice(None, '2023-12-31'), slice('2024-01-01', None)
OOSE = slice('2023-12-29', None)   # from the 2023 year-end close (equity levels; OOS stays for per-day series)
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
C = {'any of 3': n >= 1, 'at least 2 of 3': n >= 2, 'all 3': n == 3, 'stress or pcr (no liq)': (V.stress + V.pcr) >= 1}
f = lambda x: f"{x['cagr'] * 100:6.2f} / {x['sharpe']:.2f} / {x['max_dd'] * 100:6.2f}"
run = lambda **v: wheel(bt, 'QQQ', **(base | v))[0].reindex(sess)
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd;  frontier = constant lev at the same average')
K = {}
for L in (1.0, 1.1, 1.2, 1.3, 1.4, 1.5):
    e = run(lev=L); K[L] = stats(e)
    print(f"{f'constant {L:.1f}x':38s} avg {L:.2f}x {f(stats(e))} | {f(stats(e[IS]))} | {f(stats(e[OOSE]))}")
Ls = sorted(K)
fr = lambda a, k: np.interp(a, Ls, [K[x][k] for x in Ls])
for n, c in C.items():
    c = c.reindex(sess, method='ffill').fillna(False).astype(bool)
    a = 1 + 0.5 * c.mean()
    e = run(lev=pd.Series(1.0, sess).where(~c, 1.5)); s = stats(e)
    print(f"{f'1.5x when {n}':38s} avg {a:.2f}x (IS {c[IS].mean():.0%} OOS {c[OOS].mean():.0%} on) {f(s)} | {f(stats(e[IS]))} | {f(stats(e[OOSE]))}"
          f"  | frontier {fr(a, 'cagr') * 100:6.2f} / {fr(a, 'sharpe'):.2f} / {fr(a, 'max_dd') * 100:6.2f}  edge {(s['cagr'] - fr(a, 'cagr')) * 100:+.2f} pt")
