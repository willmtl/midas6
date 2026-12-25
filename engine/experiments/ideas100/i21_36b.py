"""Follow-ups of ideas 21-36 (2026-12-25): the two not-refuted leads gated further.
36 stock-bond correlation: boost the stack when the 60d QQQ-TLT correlation is >= a threshold (bond hedges failing =
inflation regime), window/threshold grid, matched constant-leverage controls.
28b ITB while the lumber PPI is falling: 25% ITB on margin on top of the full stack (as idea 6), momentum-window grid,
control = same ITB on margin always held."""
import sys; sys.path.insert(0, 'engine/experiments/ideas100')
from h import *
def rel(s, days): s = s.copy(); s.index = s.index + pd.Timedelta(days=days); return s
ret = lambda t: px(t).pct_change().reindex(IDX).fillna(0)
head('36b stack x1.5 when QQQ-TLT corr >= threshold'); base()
q, t = px('QQQ').pct_change(), px('TLT').pct_change()
for n in (40, 60, 120):
    cr = q.rolling(n).corr(t)
    for th in (-.2, 0, .2):
        for hi in (1.5, 2.0):
            on = cr >= th; o = lag(on.astype(float)).fillna(1)
            gate(f'36b corr{n}d >= {th:+.1f}', on, 1.0, hi=hi); lev(float((o * hi + (1 - o)).mean()))
head('28c stack + 25% ITB on margin while lumber PPI n-month change < 0'); base()
I = ret('ITB'); lu = rel(fred('WPU081'), 45)
def marg(nm, on, w=.25):
    o = lag(on.astype(float)).fillna(0)
    row(f'{nm} (in {o.mean():.0%})', RS + w * o * (I - TB - .015 / 252) - o.diff().abs().fillna(0) * w * .001)
marg('28c control: ITB always', pd.Series(True, IDX))
for k in (1, 2, 3, 6):
    marg(f'28c lumber {k}m change < 0', lu.pct_change(k) < 0)
    marg(f'28c lumber {k}m change > 0 (placebo side)', lu.pct_change(k) > 0)
for k in (3,):
    on = lu.pct_change(k) < 0; tails(f'28c ITB next 20d by lumber {k}m change', lu.pct_change(k)) if False else None
    o = lag(on.astype(float)).fillna(0); f = (1 + I).rolling(20).apply(np.prod, raw=True).shift(-19) - 1
    for half, sl in (('IS', slice(None, '2023')), ('OOS', slice('2024', None))):
        a, b = f[sl][o[sl] == 1].dropna(), f[sl][o[sl] == 0].dropna()
        OUT.append(f'  ITB next 20d {half}: lumber falling med {a.median()*100:5.2f} p10 {a.quantile(.1)*100:6.2f} | rising med {b.median()*100:5.2f} p10 {b.quantile(.1)*100:6.2f}')
    y = RS + .25 * o * (I - TB - .015 / 252); OUT.append('  28c 3m by year (sleeve contribution %): ' + ' '.join(f"{k.year}:{v*100:+.1f}" for k, v in ((1 + y).resample('YE').prod() - (1 + RS).resample('YE').prod()).items()))
save('ideas100_21_36b', 'Ideas 21-36 follow-ups: stock-bond correlation boost, lumber-falling ITB sleeve', 'VERDICT')
