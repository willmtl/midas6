"""Corporate buyback blackout windows (Cziraki, Lyandres & Michaely 2021 on insider/buyback windows; sell-side "blackout
period" folklore: buybacks, the largest net buyer of US stocks, stop from ~2 weeks before quarter end until ~2 days after
each firm reports, so most of the S&P is blacked out from mid-last-month of the quarter to ~a month into the next).
Calendar approximation: blackout = 14 days before a quarter end through 30 days after; open = the rest. Mean daily QQQ/SPY
return in each window 2000+ [2000-2019 | 2020+], then as a put-leverage switch on the final QQQ wheel (1.5x in the open
window, else 1.0x) vs constant leverage at the same average (frontier).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_blackout.py"""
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


def blackout(ix):
    qe = ix.to_period('Q').to_timestamp(how='end').normalize()   # this quarter's end
    return pd.Series(((qe - ix).days <= 14) | ((ix - (qe - pd.offsets.QuarterEnd())).days <= 30), ix)


for tk in ('QQQ', 'SPY'):
    r = data.bars(tk, '2000-01-01').adj_close.pct_change().dropna()
    b = blackout(r.index)
    for a, z in (('2000-2019', r[:'2019']), ('2020+', r['2020':])):
        bb = b[z.index]
        d = z[~bb].mean() - z[bb].mean()
        se = (z[~bb].var() / (~bb).sum() + z[bb].var() / bb.sum()) ** .5
        print(f"{tk} {a}: open {z[~bb].mean() * 1e4:+.1f} bp ({(~bb).mean():.0%} of days) blackout {z[bb].mean() * 1e4:+.1f} bp  diff t {d / se:+.1f}"
              f"  Sharpe open-only {z.where(~bb, 0).mean() / z.where(~bb, 0).std() * 252 ** .5:.2f} B&H {z.mean() / z.std() * 252 ** .5:.2f}")
C = {'open window (not blackout)': ~blackout(sess), 'blackout (control)': blackout(sess)}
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
