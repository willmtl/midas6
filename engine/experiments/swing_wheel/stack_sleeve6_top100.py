# Is "replace the 4%-day sleeve with 6%+ top 100" (stack_sleeve6.md) more than the crash rebounds? Both sleeves on the live stack,
# with and without the crash-rebound entry days (10+ top-500 6%+ entries on one close), plus per-year CAGR.
src = open('engine/experiments/swing_wheel/stack_sleeve6.py').read()
exec(src[:src.index('ADD = {')])
X6 = X[X.day >= .06]; crash = set(X6.d_in[X6.groupby('d_in').r.transform('size') >= 10])
six = X[X.top100 & (X.day >= .06)]
V = {'current 4%-day top 100': cur, '6%+ top 100': six,
     'current 4%-day top 100, no crash days': cur[~cur.d_in.isin(crash)], '6%+ top 100, no crash days': six[~six.d_in.isin(crash)]}
sr = G['A+3D c3 a1.0 m1 cal vix>13'].pct_change().fillna(0).reindex(sess).fillna(0)
E = {'stack alone': sr}
for k, g in V.items():
    R_, N_ = sl(g, 5); E[k] = (1 - .3 * N_) * sr + .3 * R_
    t = g[g.d_in.isin(sess)]
    print(f"TRADES {k:40s} n {len(t)} IS {t[t.d_in < '2024'].r.mean()*100:+.2f} OOS {t[t.d_in >= '2024'].r.mean()*100:+.2f} crash-day share {t.d_in.isin(crash).mean():.0%}")
for k, x in E.items():
    y = (1 + x).groupby(x.index.year).prod() - 1
    print(f"ROW {k:40s} {st(eq(x))} | years " + ' '.join(f"{a}:{b*100:+.1f}" for a, b in y.items()))
