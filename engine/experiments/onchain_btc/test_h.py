# Last dashboard charts from BGeometrics (2022-12+): LTH MVRV, NVT golden cross (NVTS), RHODL, binary CDD (built from CDD).
exec(open("test_f.py").read().split("\nR = {")[0])
lm = bg('lth-mvrv'); nv = bg('nvts'); rh = bg('rhodl-ratio'); cdd = bg('cdd')
ngc = (nv.rolling(10).mean() - nv.rolling(30).mean()) / nv.rolling(365, min_periods=200).std()   # NVT golden cross z
bcdd = (cdd > cdd.rolling(365, min_periods=200).mean()).astype(float)                          # binary CDD: old coins moving
R = {'LTH MVRV > its 90d avg': lm > lm.rolling(90).mean(), 'LTH MVRV < 1.5 (not overheated)': lm < 1.5,
     'NVT golden cross < 0 (network value cheap vs flow)': ngc < 0, 'NVT golden cross > 1.6 (overheated) -> out': ngc < 1.6,
     'RHODL below its 365d median': rh < rh.rolling(365, min_periods=200).median(), 'RHODL falling 30d': rh < rh.shift(30),
     'binary CDD 30d share < 50% (old coins quiet)': bcdd.rolling(30).mean() < .5, 'binary CDD = 0 today': bcdd == 0}
def strat(sg):
    pos = sg.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001
def sh(x): return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan
for per, (a_, b) in {'2023-24': ('2023', '2024'), '2025-26': ('2025', '2026')}.items():
    print(f"\n{per}:  buy-hold {sh(r[a_:b]):5.2f}   saved sleeve {sh(strat(SAVED)[a_:b]):5.2f}")
    for n, g in R.items():
        g = g.reindex(idx).fillna(False).astype(bool)
        print(f"   {n:52s} alone {sh(strat(g)[a_:b]):5.2f}   saved AND this {sh(strat(SAVED & g)[a_:b]):5.2f}")
print(f"\nnow: LTH MVRV {lm.dropna().iloc[-1]:.2f}, NVT cross {ngc.dropna().iloc[-1]:+.2f}, RHODL {rh.dropna().iloc[-1]:.0f}, binary CDD 30d {bcdd.rolling(30).mean().dropna().iloc[-1]:.0%}")
