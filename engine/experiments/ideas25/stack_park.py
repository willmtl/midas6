# Parked ideas 4 (in-the-money covered call) and 25 (conformal put strike) inside the full live stack: the live wheel call
# (cap=208_627) gets PARK's override, the rest of the stack_iter_check chain runs unchanged; prints "A+3D take 4x, wait".
#   PARK=cd0.70 | conf0.05 | pd0.15 | base
#   deck-stack exec backend -- env PARK=cd0.70 PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/ideas25/stack_park.py
import os
import numpy as np, pandas as pd
import engine.experiments.wheel_gated_put_check  # noqa: F401  its import-time grid runs before the patch
import engine.experiments.wheel as WH
from engine import data

P = os.environ.get('PARK', 'base')
b = data.bars('QQQ', '2013-01-01')
lr = np.log(b.adj_close).diff()
ew = np.sqrt((lr ** 2).ewm(alpha=0.06).mean() * 252).shift(1)
z5 = (np.log(b.adj_close).shift(-5) - np.log(b.adj_close)) / (ew * np.sqrt(5 / 252))


def conformal(a):
    def choose(f, right, surf, sh, cash):
        if right != 'P' or surf is None or surf.empty:
            return None
        cal = z5[(z5.index < f - pd.Timedelta(days=8)) & (z5.index >= f - pd.Timedelta(days=3 * 365))].dropna()
        ex = surf.dte.unique(); dte = ex[np.abs(ex - 7).argmin()]
        g = surf[(surf.dte == dte) & (surf.bid > 0)]
        k = b.close[:f].iloc[-1] * np.exp(cal.quantile(a) * ew[:f].iloc[-1] * np.sqrt(dte / 7 * 5 / 252))
        if g.empty or not np.isfinite(k) or len(cal) < 250:
            return None                                   # falls back to the 0.20-delta pick
        row = g.iloc[(g.strike - k).abs().values.argmin()]
        return row, int(cash // (row.strike * 100))
    return choose


kw = {'cd': float(P[2:])} if P.startswith('cd') else {'pd_': float(P[2:])} if P.startswith('pd') else \
     {'choose': conformal(float(P[4:]))} if P.startswith('conf') else {}
_w = WH.wheel
def wheel(*a, **k):
    if k.get('cap') == 208_627:
        if 'pd_' in kw:
            a = a[:4] + (kw['pd_'],) + a[5:]
        k.update({x: y for x, y in kw.items() if x != 'pd_'})
    return _w(*a, **k)
WH.wheel = wheel

s = open('engine/experiments/stack_iter_check.py').read()
s = s.replace("open('engine/reports/stack_iter_check.txt', 'a').write('\\n'.join(out) + '\\n')\n", "")
s = s.replace('"reports/stack_realism.txt", "reports/stack_iter_check.txt"', '"reports/stack_realism.txt", "/tmp/park_scratch.txt"')
exec(s)

g = G['A+3D take 4x, wait']
def st(x):
    r = x.pct_change().dropna()
    yrs = (x.index[-1] - x.index[0]).days / 365.25
    return f'{((x.iloc[-1] / x.iloc[0]) ** (1 / yrs) - 1) * 100:6.2f}/{r.mean() / r.std() * 252 ** .5:5.2f}/{((x / x.cummax()) - 1).min() * 100:6.2f}'
m = g.resample('ME').last().pct_change().dropna()
top2 = g.pct_change().dropna(); top2 = top2[~top2.index.to_period('M').isin(m.nlargest(2).index.to_period('M'))]
ns = [l for l in logA if l[1] in ('sold P', 'sold C')] if 'logA' in dir() else []
line = (f'{P:9s} stack all {st(g)} | IS {st(g[:"2023"])} | OOS {st(g["2024":])} | Shp-top2m {top2.mean() / top2.std() * 252 ** .5:.2f}'
        f' | worst3 months {", ".join(f"{v*100:+.1f}" for v in m.nsmallest(3))} | wheel alone {st(e)} OOS {st(e["2024":])}'
        f' | assigned {sum(l[1] == "assigned" for l in log)} called away {sum(l[1] == "called away" for l in log)} puts {sum(l[1] == "sold P" for l in log)}')
print(line)
open('engine/reports/ideas25_park.txt', 'a').write(line + '\n')
