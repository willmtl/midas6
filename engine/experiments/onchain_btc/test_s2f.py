# Stock-to-Flow (bitbo chart), rebuilt from Coin Metrics supply. S2F = supply / last-365d new coins; PlanB model price = exp(-1.84) * S2F^3.36.
exec(open('test_e.py').read().split("PER = {")[0])
sup = B.SplyCur.reindex(idx); flow = sup - sup.shift(365); s2f = sup / flow
model = np.exp(-1.84) * s2f ** 3.36; dev = P / model           # deflection: price / model
cr = (gls < gls.rolling(90).mean()).reindex(idx); crowd = cr.where(idx >= pd.Timestamp('2022-03-01'), True).fillna(False).astype(bool)
SAVED = ADOPT & crowd
R = {'price < S2F model (deflection < 1)': dev < 1, 'deflection < 0.5 (deep value)': dev < .5, 'deflection > 1': dev > 1,
     'deflection rising 30d': dev > dev.shift(30), 'deflection < its 365d median': dev < dev.rolling(365).median()}
def strat(sg):
    pos = sg.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001
def sh(x): return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan
PER = {'2014-19': ('2014', '2019'), '2020-23': ('2020', '2023'), '2024+': ('2024', '2026')}
print(' ' * 46 + '  '.join(f'{p:>16s}' for p in PER) + '   (alone / saved AND this)')
print(f"{'buy-hold':44s}" + ''.join(f"{sh(r[a:b]):17.2f}" for a, b in PER.values()))
print(f"{'saved sleeve':44s}" + ''.join(f"{sh(strat(SAVED)[a:b]):17.2f}" for a, b in PER.values()))
for n, g in R.items():
    g = g.reindex(idx).fillna(False).astype(bool)
    print(f"{n:44s}" + ''.join(f"{sh(strat(g)[a:b]):9.2f} /{sh(strat(SAVED & g)[a:b]):5.2f} " for a, b in PER.values()))
print(f"\nnow: S2F {s2f.dropna().iloc[-1]:.0f}, model price ${model.dropna().iloc[-1]:,.0f}, BTC ${P.dropna().iloc[-1]:,.0f}, deflection {dev.dropna().iloc[-1]:.2f}")
for y in ('2021-11-10', '2022-11-21', '2024-03-14', '2025-10-06'):
    print(f"  {y}: price ${P[:y].iloc[-1]:,.0f} vs model ${model[:y].iloc[-1]:,.0f}")
