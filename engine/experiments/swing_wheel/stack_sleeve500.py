# Swing sleeve from the point-in-time top 500 and by up-day size (user, 2026-12-24: "try expanding to top 500 for the 4% and
# 3% sleeve and maybe we will discover a 5% 6% one in lower cap"). Trades from backend/swing_dump500.py (pullback10 entry,
# +20% / 21 sessions / no stop). Per trade by up-day bucket x universe (top 100 vs ranks 101-500), IS 2017-23 / OOS 2024+;
# then as the sleeve on the live stack and the no-calendar stack (stack_mix_new.py sleeve: 30% while open, funded from the stack).
# shortcut: daily rebalance, as there; scanner's 1.5x std floor still applies (big-vol names need bigger days).
src = open('engine/experiments/swing_wheel/stack_mix_new.py').read()
exec(src[:src.index('SH = ')])
G2 = pd.read_csv('engine/.cache/stack_nocal_grid.csv', index_col=0, parse_dates=True)
X = pd.read_csv('engine/.cache/swing_entry500.csv', parse_dates=['d_in', 'd_out']); X = X[(X.entry == 'pullback10') & X.r.notna()]
X['b'] = pd.cut(X.day, [.03, .04, .05, .06, 9], right=False, labels=['3-4%', '4-5%', '5-6%', '6%+'])
X['filt'] = (X.vr >= 1.3) & X.phigh & X.q20
print("Per trade (n, mean %, share <= -10%, share >= +20%), IS 2017-23 | OOS 2024+")
for u, mu in (('top 100', X.top100), ('ranks 101-500', ~X.top100)):
    for bk in ['3-4%', '4-5%', '5-6%', '6%+']:
        for fl in (False, True):
            g = X[mu & (X.b == bk) & (X.filt if fl else True)]
            cell = lambda h: f"{len(h):4d} {h.r.mean()*100:+6.2f} {(h.r <= -.1).mean():4.0%} {(h.r >= .2).mean():4.0%}" if len(h) else "   0"
            print(f"{u:14s} {bk:5s} {'filtered' if fl else 'all':9s} | {cell(g[g.d_in < '2024'])} | {cell(g[g.d_in >= '2024'])}")
V = {'4%+ top 100 (current file)': (T[T.entry == 'pullback10'], 5)}
for nm, m, S_ in (('4%+ top 100', X.top100 & (X.day >= .04), 5), ('4%+ top 500', X.day >= .04, 5), ('4%+ top 500, 10 slots', X.day >= .04, 10),
                  ('3%+ top 100', X.top100, 5), ('3%+ top 500', X.day >= .03, 5), ('3%+ top 500 filtered', X.filt, 5),
                  ('5%+ top 500', X.day >= .05, 5), ('6%+ top 500', X.day >= .06, 5), ('5%+ ranks 101-500', ~X.top100 & (X.day >= .05), 5),
                  ('4%+ top 100 + 5%+ ranks 101-500', (X.top100 & (X.day >= .04)) | (~X.top100 & (X.day >= .05)), 5)):
    V[nm] = (X[m], S_)
SL = {k: sleeve(g[g.d_in.isin(sess)].sort_values('d_in'), S_) for k, (g, S_) in V.items()}
print(f"\n{'':62s} full 2020-03..        | IS 2020-23            | OOS 2024+")
for nm, src_ in (('A+3D c3 a1.0 m1 cal vix>13', G), ('A+3D c0 a1.5 m2 mid', G2)):
    sr = src_[nm].pct_change().fillna(0).reindex(sess).fillna(0)
    print(f"{nm[5:] + ' alone':62s} {st(eq(sr))}")
    for k, (R_, N_) in SL.items():
        print(f"{'  + sleeve ' + k:62s} {st(eq((1 - .3 * N_) * sr + .3 * R_))}  trades {len(V[k][0])}, full {(N_ >= .999).mean():.0%}, busy {(N_ > 0).mean():.0%}")
