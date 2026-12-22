"""Jobs report (NFP) announcement premium (Savor & Wilson 2013, JFQA "How much do investors care about macroeconomic risk?
Evidence from scheduled economic announcements": market excess returns on CPI/PPI/employment/FOMC days are far higher).
FOMC and CPI were tested before (six_option_ideas, calendar_academic); this is the employment report. Release date rule
(BLS): third Friday after the week containing the 12th of the reference month (holiday/shutdown moves ignored).
Mean QQQ/SPY close-to-close return on release days vs other days [all | <=2023 | 2024+], then as a put-leverage switch on the
final QQQ wheel: 1.5x on the session before the release (puts sold into it) or the whole release week, vs frontier.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_nfp.py"""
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

ms = pd.date_range('2015-01-01', '2027-12-01', freq='MS')
d12 = ms + pd.Timedelta(days=11)
nfp = pd.DatetimeIndex(d12 + pd.to_timedelta((5 - d12.weekday) % 7 + 20, unit='D'))   # Saturday of the 12th's week + 20 days
for tk in ('QQQ', 'SPY'):
    r = data.bars(tk, '2015-01-01').adj_close.pct_change().dropna()
    on = r.index.isin(nfp)
    for a, z, o in (('all', r, on), ('<=2023', r[:'2023'], on[:len(r[:'2023'])]), ('2024+', r['2024':], on[len(r[:'2023']):])):
        d = z[o].mean() - z[~o].mean()
        print(f"{tk} {a} from {r.index[0].date()}: release days n {o.sum()} {z[o].mean() * 1e4:+.1f} bp, others {z[~o].mean() * 1e4:+.1f} bp,"
              f" t {d / (z[o].var() / o.sum() + z[~o].var() / (~o).sum()) ** .5:+.1f}")
s = pd.Series(sess, sess)
pre = s.shift(-2).isin(nfp)   # lev is read on the signal day and the put fills next session: fill on the session before NFP
wk = pd.Series(sess.to_period('W').isin(nfp.to_period('W')), sess)
C = {'session before NFP': pre, 'NFP week': wk, 'not NFP week (control)': ~wk}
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
