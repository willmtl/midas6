"""TEST A returns: run after test_a.py features are checked."""
import sys; sys.path.insert(0, 'engine/experiments/buyback_verify')
import numpy as np, pandas as pd
from test_a import T
K = T.y.notna(); cut = T.y[T.IS & K].quantile(2 / 3); T['g'] = np.where(~K, 'unknown', np.where(T.y >= cut, 'heavy', 'other'))
print(f"heavy cut (IS top tercile of known): trailing 12-month buybacks >= {100*cut:.2f}% of market value; known {K.sum()} of {len(T)} (IS {(K&T.IS).sum()} of {T.IS.sum()}, OOS {(K&~T.IS).sum()} of {(~T.IS).sum()}); explicit zeros {(T.y==0).sum()}")
def ci(g, B=10000):
    a = g.assign(m=g.d_in.dt.strftime('%Y-%m'), h=(g.g == 'heavy') * 1.); a = a.assign(s=a.h * a.r, k=(1 - a.h) * a.r, nk=1 - a.h).groupby('m')[['s', 'h', 'k', 'nk']].sum().values
    b = a[np.random.default_rng(0).integers(0, len(a), (B, len(a)))].sum(1)
    with np.errstate(all='ignore'): v = b[:, 0] / b[:, 1] - b[:, 2] / b[:, 3]
    return len(a), np.nanpercentile(v, [2.5, 97.5]) * 100
for p, m in (('IS to 2023', T.IS), ('OOS 2024+', ~T.IS)):
    print(f"\n=== {p}")
    for c in ('heavy', 'other', 'unknown'):
        x = T.r[m & (T.g == c)]
        print(f"  {c:8s} n {len(x):3d} mean {100*x.mean():+.2f}% med {100*x.median():+.2f}% win {100*(x>0).mean():.0f}% w/o best 5 {100*np.sort(x)[:-5].mean() if len(x)>5 else np.nan:+.2f}%")
    g = T[m & K]; h, o = g.r[g.g == 'heavy'], g.r[g.g == 'other']; n, (lo, hi) = ci(g)
    print(f"  heavy minus other {100*(h.mean()-o.mean()):+.2f} pp, 95% CI by entry month ({n} months) [{lo:+.2f}, {hi:+.2f}]; heavy names {g[g.g=='heavy'].t.value_counts().head(8).to_dict()}")
    for lab, q in (('all trades', T[m]), ('known only', g)):
        r = q.r.values; w = np.where(q.g == 'heavy', 1.5, 1.); k = int((w > 1).sum()); rng = np.random.default_rng(1); real = (w * r).sum() / w.sum(); C = []
        for _ in range(5000): z = np.ones(len(r)); z[rng.choice(len(r), k, replace=False)] = 1.5; C.append((z * r).sum() / z.sum())
        print(f"  1.5x on {k} heavy, {lab} (n {len(r)}): equal weight {100*r.mean():+.3f}%, sized {100*real:+.3f}%, random median {100*np.median(C):+.3f}%, percentile {100*(np.array(C)<real).mean():.1f}")
