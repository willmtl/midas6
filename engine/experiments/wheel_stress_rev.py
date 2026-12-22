"""Short-term correlated stress reversal (Quantpedia blog "Short-Term Correlated Stress Reversal Trading", 2025): a pullback
in equities is a better reversal buy when correlated stress assets confirm it (credit sells off, VIX jumps) at the same time.
Stress day = QQQ 3-day return < -3% and either HYG 3-day < -1% or VIX 3-day change > +25%; equity-only pullback (QQQ < -3%
without confirmation) as the control. QQQ next-5-session return after each kind vs all days [<=2023 | 2024+], then as a
put-leverage switch on the final QQQ wheel (1.5x for the 5 sessions after a stress day) vs constant leverage at the same average.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_stress_rev.py"""
import dataclasses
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
from engine import data

q = data.bars('QQQ', '2016-01-01').adj_close
h = data.bars('HYG', '2016-01-01').adj_close.reindex(q.index).ffill()
vix = pd.read_csv('engine/.cache/fred/VIXCLS.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna().shift(1).reindex(q.index).ffill()   # FRED lag 1: posts the next day
dq, dh, dv = q.pct_change(3), h.pct_change(3), vix.pct_change(3)
conf = (dh < -0.01) | (dv > 0.25)
S = {'stress (QQQ & credit/VIX)': (dq < -0.03) & conf, 'equity-only pullback (control)': (dq < -0.03) & ~conf}
fwd = q.shift(-5) / q - 1
for lab, s in S.items():
    for a, sl in (('<=2023', slice(None, '2023')), ('2024+', slice('2024', None))):
        m, z = s[sl], fwd[sl].dropna()
        m = m.reindex(z.index).fillna(False)
        print(f"{lab:32s} {a}: n {m.sum():4d} next 5d {z[m].mean() * 100:+.2f}% vs {z[~m].mean() * 100:+.2f}% (t {(z[m].mean() - z[~m].mean()) / (z[m].var() / m.sum() + z[~m].var() / (~m).sum()) ** .5:+.1f}, overlapping)")


def after(s, k=5):   # on for the k sessions after a signal close (puts sold at that close onward)
    return s.astype(float).rolling(k, min_periods=1).max().astype(bool)


C = {'5 sessions after stress': after(S['stress (QQQ & credit/VIX)']), '5 sessions after equity-only (control)': after(S['equity-only pullback (control)'])}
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
