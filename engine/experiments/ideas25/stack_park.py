# Parked ideas 4 (in-the-money covered call) and 25 (conformal put strike) inside the full live stack: the live wheel call
# (cap=208_627) gets PARK's override, the rest of the stack_iter_check chain runs unchanged; prints "A+3D take 4x, wait".
#   PARK=cd0.70 | conf0.05 | pd0.15 | base
#   deck-stack exec backend -- env PARK=cd0.70 PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/ideas25/stack_park.py
import builtins, io, os
import numpy as np, pandas as pd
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
# patch the live wheel call's text (wheel_batch4 re-execs inspect.getsource(wheel), so no wrapper on WH.wheel)
LIVE = 'True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,'
builtins.PARK_KW = {x: y for x, y in kw.items() if x != 'pd_'}
_open = builtins.open
def _park_open(f, *a, **k):
    if str(f).endswith('engine/experiments/wheel_all_leads.py'):
        t = _open(f, *a, **k).read()
        assert t.count(LIVE) == 1
        return io.StringIO(t.replace(LIVE, f"True, {kw.get('pd_', 0.20)}, dte=7, exp_same=True, cap=208_627, **{{'cd': 0.5, **PARK_KW}},"))
    return _open(f, *a, **k)
builtins.open = _park_open

s = open('engine/experiments/stack_iter_check.py').read()
s = s.replace("open('engine/reports/stack_iter_check.txt', 'a').write('\\n'.join(out) + '\\n')\n", "")
s = s.replace('"reports/stack_realism.txt", "reports/stack_iter_check.txt"', f'"reports/stack_realism.txt", ".cache/park_scratch_{P}.txt"')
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
