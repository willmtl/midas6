"""Average stock correlation (Pollet & Wilson 2010, JFE "Average correlation and stock market returns"): market variance
moves with average correlation, and high average correlation predicts higher market returns (aggregate risk), while
average stock variance does not. Top 500 by dollar volume (xs_cgo.py loader), 2017+: rho = var(equal-weight return) /
mean(stock vol)^2 over 63 sessions (large-N approximation), known at the close. First the month-end slope t of next-month
QQQ return, then rho as a put-leverage switch on the final QQQ wheel (1.5x when rho above its expanding median, else 1.0x)
vs constant leverage at the same average (frontier).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/wheel_avgcorr.py"""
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
rho = (rw.mean(1).rolling(63).var() / rw.rolling(63, min_periods=40).std().mean(1) ** 2).shift()['2017':]   # previous close
q = data.bars('QQQ', '2016-01-01').adj_close
me = rho.groupby(rho.index.to_period('M')).tail(1)
y = (q.shift(-21) / q - 1).reindex(me.index)
for a, b in (('2017', '2030'), ('2017', '2021'), ('2022', '2030')):
    z = y[a:b].dropna(); x = me.reindex(z.index)   # month-ends without a full next month (data end) left out, not counted as 0
    cr = np.corrcoef(x, z)[0, 1]
    print(f"rho -> next-month QQQ {a}-{b}: n {len(x)} corr {cr:+.2f} t {cr * ((len(x) - 2) / (1 - cr ** 2)) ** .5:+.1f}")
C = {'avg corr > expanding median': rho > rho.expanding(250).median(), 'avg corr > 1y median': rho > rho.rolling(250).median(),
     'avg corr < expanding median (control)': rho < rho.expanding(250).median()}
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
