# 4%-day pullback swing sleeve vs the same sleeve with 3%-day signals added (user: "what if we add the 3%", 2026-12-24).
# 3%-day trades from backend/swing_dump3.py (3..4% up days only; filtered = volume >= 1.3x + close > prior high + QQQ < 20d).
# Sleeve as stack_mix_new.py: 5 slots, 30% while open, funded from the stack. shortcut: daily rebalance, as there.
src = open('engine/experiments/swing_wheel/stack_mix_new.py').read()
exec(src[:src.index('SH = ')])
G2 = pd.read_csv('engine/.cache/stack_nocal_grid.csv', index_col=0, parse_dates=True)
def add3(f):
    x = pd.read_csv(f, parse_dates=['d_in', 'd_out']); x = x[x.d_in.isin(sess)]
    return pd.concat([T[T.entry == 'pullback10'], x[x.entry == 'pullback10']]).sort_values('d_in')
SL = {'4% only': sleeve(T[T.entry == 'pullback10'], 5),
      '4% + 3% filtered': sleeve(add3('engine/.cache/swing_entry3.csv'), 5),
      '4% + 3% all': sleeve(add3('engine/.cache/swing_entry3_nofilt.csv'), 5)}
print(f"{'':58s} full 2020-03..        | IS 2020-23            | OOS 2024+")
for nm, src_ in (('A+3D c3 a1.0 m1 cal vix>13', G), ('A+3D c0 a1.5 m2 mid', G2)):
    sr = src_[nm].pct_change().fillna(0).reindex(sess).fillna(0)
    print(f"{nm[5:] + ' alone':58s} {st(eq(sr))}")
    for k, (R_, N_) in SL.items():
        print(f"{nm[5:] + ' + sleeve ' + k:58s} {st(eq((1 - .3 * N_) * sr + .3 * R_))}  slots full {(N_ >= .999).mean():.0%}, busy {(N_ > 0).mean():.0%}")
