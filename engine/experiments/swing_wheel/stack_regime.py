# Which leg earns in which market regime (user: "i think we need to adapt better the allocation depending on market condition",
# 2026-12-22). Regimes known the day before: VIX close bucket, QQQ vs its 200-day average. Stack columns from stack_cal_fill.csv;
# sleeve = the 4%-day pullback10 trades, return on the capital deployed (R / N on days with a slot open).
import engine.data as D_
_b = D_.bars; D_.bars = lambda tk, start="2019-01-01", end=None: _b(tk, start, end or "2026-12-20")   # shortcut: EODHD 402 (quota), bars pinned to the 2026-12-20 cache
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[:src.index('print(')])
G = pd.read_csv('engine/.cache/stack_cal_fill.csv', index_col=0, parse_dates=True)
R, N = sleeve(T[T.entry == 'pullback10'], 5)
VX = D_.fred('VIXCLS').reindex(sess, method='ffill').shift(1)
up = (q / q.rolling(200).mean() > 1).reindex(sess, method='ffill').shift(1)
reg = {'VIX<15': VX < 15, 'VIX15-20': (VX >= 15) & (VX < 20), 'VIX20-25': (VX >= 20) & (VX < 25), 'VIX25-30': (VX >= 25) & (VX < 30),
       'VIX>30': VX >= 30, 'QQQ>200d': up == True, 'QQQ<200d': up == False}
legs = {nm: G[c].pct_change().fillna(0).reindex(sess).fillna(0) for nm, c in
        (('c0', 'A+3D c0 a1.0 m1 vix>13 mid'), ('c3 mid', 'A+3D c3 a1.0 m1 vix>13 mid'), ('c3 half', 'A+3D c3 a1.0 m1 vix>13 fill 0.50'))}
legs['sleeve'] = (R / N).where(N > 0)
per = {'IS': (sess >= '2020-03-01') & (sess < '2024-01-01'), 'OOS': sess >= '2024-01-01'}
print("ann ret % / Sharpe / worst day % / days   (sleeve: days with a trade open)")
for rn, m in reg.items():
    out = []
    for pn, pm in per.items():
        for ln, r in legs.items():
            x = r[m.values & pm].dropna()
            out.append(f"{pn} {ln}: {x.mean() * 252 * 100:6.1f} / {x.mean() / x.std() * 252 ** .5 if x.std() > 0 else 0:5.2f} / {x.min() * 100:5.1f} / {len(x):4d}")
    print(f"{rn:9s} " + "\n          ".join(out))
