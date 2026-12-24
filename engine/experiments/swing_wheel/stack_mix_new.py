# New stack (expiry-day roll rule, calendars only when VIX > 13; engine/.cache/stack_vix13.csv from stack_vix13_check.py) +
# 4%-day pullback swing sleeve (5 x 6%, funded from the stack while open) + shell short book (2% a trade, SPY hedged), as
# stack_sleeve_shells.py did on the old stack (user: "we havent mixed our 4% technique and other tchnique in there", 2026-12-22).
# shortcut: daily rebalance, as stack_sleeve_shells.py.
import engine.data as D_
_b = D_.bars; D_.bars = lambda tk, start="2019-01-01", end=None: _b(tk, start, end or "2026-12-20")   # shortcut: EODHD 402 (quota), bars pinned to the 2026-12-20 cache that stack_sleeve_shells.py used
from engine.experiments import auditor_scan as A
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
G = pd.read_csv('engine/.cache/stack_vix13.csv', index_col=0, parse_dates=True)
df = pd.read_csv('engine/.cache/shell_shorts.csv', dtype={'filed': str}); clean = df[(df.entry_px >= 5) & df.short_5.notna()]
eq = lambda r: CAP * (1 + r).cumprod()
R, N = sleeve(T[T.entry == 'pullback10'], 5)
SH = {fee: A.book(clean, 2015, fee=fee)[0].pct_change().reindex(sess).fillna(0) for fee in (0.0, 0.20)}
print(f"{'':44s} full 2020-03..        | IS 2020-23            | OOS 2024+")
for nm in ('A+3D c3 a1.0 m1 cal vix>13', 'A+3D c6 a1.5 m2 cal vix>13'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0); b = (1 - .3 * N) * sr + .3 * R
    print(f"{nm[5:] + ' alone':44s} {st(eq(sr))}")
    print(f"{nm[5:] + ' + sleeve':44s} {st(eq(b))}")
    print(f"  corr stack/sleeve {sr.corr(R):.2f}, stack/shells {sr.corr(SH[0.0]):.2f}")
    for fee, s in SH.items():
        for w in (.2, .3):
            print(f"{nm[5:] + f' + sleeve + shells {w:.0%} fee {fee:.0%}':44s} {st(eq((1 - w) * b + w * s))}")
    yr = ((1 + (.7 * b + .3 * SH[0.2])).groupby(sess.year).prod() - 1) * 100
    print("  30% fee 20% by year: " + ' '.join(f"{y} {v:.1f}" for y, v in yr.items()))
