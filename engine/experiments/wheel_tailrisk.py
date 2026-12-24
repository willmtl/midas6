"""Aggregate tail risk (Kelly & Jiang 2014, RFS "Tail risk and asset prices"): each month pool all daily returns of the
top 500 stocks (xs_cgo.py loader, 2017+), take those below the 5th percentile and compute the Hill estimator
lambda = mean(log(r / u)); high tail risk predicts higher market returns. Month-end slope of next-month QQQ return, then as a
put-leverage switch on the final QQQ wheel (1.5x when the last completed month's lambda is above its median), vs
constant leverage at the same average (frontier).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_tailrisk.py"""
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
from engine.experiments.auditor_scan import prices
TOP, D = 500, 0.7


def members(year):   # same as volume_batch.py
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:TOP]]


cols = {}
for y in range(2017, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-01-01']
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close), ('v', b.volume * b.close / b.adj_close)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
r = c.pct_change(fill_method=None)
spy = data.bars('SPY', '2016-01-01').adj_close.pct_change().reindex(c.index)
rm = r.where(live).mean(1)
rw = r.where(live)
mo = rw['2016-07':].index.to_period('M')
lam = pd.Series({m: (lambda x: np.log(x[x < (u := np.quantile(x, 0.05))] / u).mean() if len(x) > 1000 else np.nan)(rw.loc[mo == m].stack().dropna().values) for m in mo.unique()}).dropna()
q = data.bars('QQQ', '2016-01-01').adj_close
y = q.groupby(q.index.to_period('M')).last().pct_change().shift(-1).reindex(lam.index)
if q.index[-1] < q.index[-1] + pd.offsets.BMonthEnd(0):   # data ends mid-month: the last next-month return is partial
    y = y.drop(q.index[-1].to_period('M') - 1, errors='ignore')
for a, b in (('2017', '2030'), ('2017', '2021'), ('2022', '2030')):
    x, z = lam[a:b], y[a:b].dropna()
    x = x.reindex(z.index)
    cr = np.corrcoef(x, z)[0, 1]
    print(f"tail risk -> next-month QQQ {a}-{b}: n {len(x)} corr {cr:+.2f} t {cr * ((len(x) - 2) / (1 - cr ** 2)) ** .5:+.1f}")
lam.index = (lam.index + 1).to_timestamp()   # usable from the first day of the next month
C = {'tail risk > expanding median': lam > lam.expanding(12).median(), 'tail risk > 12m median': lam > lam.rolling(12).median(),
     'tail risk < expanding median (control)': lam < lam.expanding(12).median()}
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
