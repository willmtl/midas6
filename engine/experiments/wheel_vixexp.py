"""VIX expiration cycle (practitioner claim, e.g. Cboe/ trader lore and Bollen-Whaley style hedging-pressure work: dealers'
VIX futures/option hedges make VIX drift down into the monthly Wednesday settlement and pop afterwards, so equities firm
before and soften after). VIX expiry = the Wednesday 30 days before the third Friday of the next month (holiday moves
ignored). Mean QQQ return and VIX change in the 5 sessions before vs after each expiry, then as a put-leverage switch on the
final QQQ wheel (1.5x in the 5 sessions before expiry; control: the 5 after) vs constant leverage at the same average.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_vixexp.py"""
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

ms = pd.date_range('2005-01-01', '2027-12-01', freq='MS')
f3 = ms + pd.to_timedelta((4 - ms.weekday) % 7 + 14, unit='D')   # third Friday
vx = pd.DatetimeIndex(f3[1:] - pd.Timedelta(days=30))           # this month's VIX expiry, from next month's third Friday
vix = pd.read_csv('engine/.cache/fred/VIXCLS.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()
q = data.bars('QQQ', '2005-01-01').adj_close.pct_change()


def window(ix, lo, hi):   # sessions whose position relative to the next/last expiry is in [lo, hi] (0 = expiry day)
    p = pd.Series(np.arange(len(ix)), ix)
    e = p.reindex(vx, method='bfill').dropna().astype(int).values
    out = pd.Series(False, ix)
    for k in e:
        out.iloc[max(k + lo, 0):min(k + hi, len(ix) - 1) + 1] = True
    return out


for lab, lo, hi in (('5 sessions before expiry', -5, -1), ('expiry day', 0, 0), ('5 sessions after', 1, 5)):
    w = window(q.dropna().index, lo, hi)
    z = q.dropna()
    dv = vix.diff().reindex(z.index)
    for a, s in (('<=2023', slice(None, '2023')), ('2024+', slice('2024', None))):
        m, zz = w[s], z[s]
        dd = dv[zz.index]
        print(f"{lab:26s} {a} from {zz.index[0].date()}: QQQ {zz[m].mean() * 1e4:+.1f} bp vs {zz[~m].mean() * 1e4:+.1f} (t {(zz[m].mean() - zz[~m].mean()) / (zz[m].var() / m.sum() + zz[~m].var() / (~m).sum()) ** .5:+.1f}),"
              f" VIX change {dd[m].mean():+.2f} vs {dd[~m].mean():+.2f}")
C = {'5 sessions before VIX expiry': window(sess, -5, -1), '5 sessions after VIX expiry (control)': window(sess, 1, 5)}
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
