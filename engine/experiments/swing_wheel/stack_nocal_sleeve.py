# Stack without calendars and without shells, with and without the 4%-day sleeve (user: "so without the calendar and wihtout
# the shell how much are we at", 2026-12-22). Columns from engine/.cache/stack_cal_fill.csv (stack_cal_fill.py); blend as stack_mix_new.py.
import engine.data as D_
_b = D_.bars; D_.bars = lambda tk, start="2019-01-01", end=None: _b(tk, start, end or "2026-12-20")   # shortcut: EODHD 402 (quota), bars pinned to the 2026-12-20 cache
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
G = pd.read_csv('engine/.cache/stack_cal_fill.csv', index_col=0, parse_dates=True)
eq = lambda r: CAP * (1 + r).cumprod()
R, N = sleeve(T[T.entry == 'pullback10'], 5)
print(f"{'':44s} full 2020-03..        | IS 2020-23            | OOS 2024+")
for nm in ('wheel alone', 'A+3D c0 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 mid', 'A+3D c3 a1.0 m1 vix>13 fill 0.50'):
    sr = G[nm].pct_change().fillna(0).reindex(sess).fillna(0); b = (1 - .3 * N) * sr + .3 * R
    print(f"{nm + ' alone':44s} {st(eq(sr))}")
    print(f"{nm + ' + sleeve':44s} {st(eq(b))}")
