# Point 1 of the classic rotation test (user 2026-12-26: "test it all"): run the wheel + monthly put spread on the phase's sector
# instead of QQQ. Phase as goal_rotation.py (XLY/XLP, HYG/IEF, CPER/GLD vs 200-session mean; safety = 2 of 3 weak, cyclical = not
# safety and IWM/QQQ strong), read at each month-end for the next month: growth QQQ, cyclical XLF+XLI, safety XLP+XLV (half each).
# Same wheels and stitching shortcut as cheap_sector_wheel.py (switching costs ignored, flatters the rotation).
#   deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/swing_wheel/goal_rotation_wheel.py
src = open('engine/experiments/swing_wheel/cheap_sector_wheel.py').read()
exec(src[:src.index('z = pd.read_csv')])
from engine import data as D_
cl = {}
for tk in ('XLY', 'XLP', 'HYG', 'IEF', 'CPER', 'GLD', 'IWM', 'QQQ'):
    c = D_.bars(tk).adj_close.astype(float); c.index = pd.to_datetime(c.index).normalize(); cl[tk] = c
weak = lambda a, b: (cl[a] / cl[b]) < (cl[a] / cl[b]).rolling(200).mean()
n_weak = weak('XLY', 'XLP').astype(int) + weak('HYG', 'IEF').astype(int) + weak('CPER', 'GLD').astype(int)
ph = pd.Series(np.where(n_weak >= 2, 'safety', np.where(weak('IWM', 'QQQ'), 'growth', 'cyclical')), n_weak.index)
ph = ph[(cl['CPER'] / cl['GLD']).rolling(200).mean().notna()]
pm = ph.groupby(ph.index.to_period('M')).last()                     # month-end phase, held next month
idx = W['QQQ'].index
day_ph = pm.reindex(idx.to_period('M') - 1).values
print(f"\ndays by phase (month-end read): {pd.Series(day_ph).value_counts().to_dict()}")
IS = idx < pd.Timestamp('2024-01-01')


def sts(r):
    f = lambda r: (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5)
    ex = np.sort(r.to_numpy())[:-10]
    return "%6.2f / %5.2f | %6.2f / %5.2f | %6.2f / %5.2f | ex best 10 Sharpe %5.2f" % (*f(r), *f(r[IS]), *f(r[~IS]), ex.mean() / ex.std() * 252 ** .5)


print(f"{'':34s}  full CAGR / Sharpe | 2020-23 | 2024+")
for lab, R in (("wheel", W), ("wheel + put spread", WS)):
    leg = {'growth': R['QQQ'], 'cyclical': (R['XLF'] + R['XLI']) / 2, 'safety': (R['XLP'] + R['XLV']) / 2}
    rot = pd.Series(0., idx)
    for p, r in leg.items(): rot[day_ph == p] = r.reindex(idx)[day_ph == p]
    print(f"{lab:20s} rotation        {sts(rot.fillna(0))}")
    print(f"{lab:20s} QQQ             {sts(R['QQQ'].reindex(idx).fillna(0))}")
    for p in ('cyclical', 'safety'):
        m = day_ph == p
        print(f"  {p} months: rotation {100 * ((1 + rot[m]).prod() - 1):+6.1f}% vs QQQ {100 * ((1 + R['QQQ'].reindex(idx)[m]).prod() - 1):+6.1f}% (compounded over {m.sum()} days)")
