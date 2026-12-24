# 6%+ (and 4%+) up-day sleeve by cap band (user, 2026-12-24: "did you try it on all the category of caps?"): point-in-time ranks
# by yearly dollar volume 1-100, 101-200, 201-300, 301-500 (top 500 is the widest universe on disk). Per trade split into
# crash-rebound days (10+ top-500 6%+ entries on one close) vs other days; then each band as the only sleeve (replacing the
# current 4%-day top-100 one) on the live stack and the no-calendar stack. Same shortcuts as stack_sleeve500.py.
src = open('engine/experiments/swing_wheel/stack_sleeve6.py').read()
exec(src[:src.index('ADD = {')])
from swing_scanner import pit_top
P = {n: pit_top(n) for n in (100, 200, 300)}
yr = X.d_in.dt.year
X['band'] = np.select([[t in P[100].get(y, ()) for t, y in zip(X.t, yr)], [t in P[200].get(y, ()) for t, y in zip(X.t, yr)],
                       [t in P[300].get(y, ()) for t, y in zip(X.t, yr)]], ['1-100', '101-200', '201-300'], '301-500')
X6 = X[X.day >= .06]; crash = set(X6.d_in[X6.groupby('d_in').r.transform('size') >= 10])
c = lambda h: f"{len(h):3d} {h.r.mean()*100:+6.2f} <=-10% {(h.r <= -.1).mean():3.0%}" if len(h) else '  0'
for d in (.04, .06):
    for b in ('1-100', '101-200', '201-300', '301-500'):
        for cl, m in (('crash days', X.d_in.isin(crash)), ('other days', ~X.d_in.isin(crash))):
            g = X[(X.day >= d) & (X.band == b) & m]
            print(f"TRADE {d:.0%}+ ranks {b:8s} {cl:10s} | IS 2017-23 {c(g[g.d_in < '2024'])} | OOS {c(g[g.d_in >= '2024'])}")
V = {'current 4%-day top 100': cur}
for b in ('1-100', '101-200', '201-300', '301-500'):
    V[f'6%+ ranks {b}'] = X[(X.day >= .06) & (X.band == b)]
    V[f'6%+ ranks {b}, no crash days'] = X[(X.day >= .06) & (X.band == b) & ~X.d_in.isin(crash)]
V['6%+ ranks 1-200'] = X[(X.day >= .06) & X.band.isin(['1-100', '101-200'])]
V['6%+ ranks 1-300'] = X[(X.day >= .06) & X.band.isin(['1-100', '101-200', '201-300'])]
SL = {k: sl(g, 5) for k, g in V.items()}
for nm, src_ in (('A+3D c3 a1.0 m1 cal vix>13', G), ('A+3D c0 a1.5 m2 mid', G2)):
    sr = src_[nm].pct_change().fillna(0).reindex(sess).fillna(0)
    print(f"ROW {nm[5:]:24s} alone {'':34s} {st(eq(sr))}")
    for k, (R_, N_) in SL.items():
        print(f"ROW {nm[5:]:24s} + {k:38s} {st(eq((1 - .3 * N_) * sr + .3 * R_))} trades {int(V[k].d_in.isin(sess).sum())}")
