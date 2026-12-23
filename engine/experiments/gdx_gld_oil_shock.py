# Oil shock with gold flat: USO daily move |z| > 2 (z vs trailing 60-session sd) while GLD |z| < 0.5. Then miners vs gold:
# GDX - beta x GLD from the shock close over 1/5/10/20 sessions (beta 250d). Idea: oil is a miner cost, so an oil spike
# with gold flat should hurt GDX against GLD (GDX put spread + GLD call spread); a drop the reverse.
# Output: engine/reports/gdx_gld_oil_shock.txt
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l4.common import line
C = pd.DataFrame({t: D.bars(t, '2006-06-01').close for t in ('USO', 'GLD', 'GDX')}).dropna()
r = C.pct_change()
z = r / r.rolling(60).std().shift(1)
beta = r.GDX.rolling(250).cov(r.GLD) / r.GLD.rolling(250).var()
out = [f'sessions {len(C)} from {C.index[0].date()}']
for sgn, lab in ((1, 'oil UP'), (-1, 'oil DOWN')):
    ev = z.index[(z.USO * sgn > 2) & (z.GLD.abs() < .5)]
    # one event per 5 sessions (clustered shocks)
    keep, last = [], None
    for d in ev:
        i = C.index.get_loc(d)
        if last is None or i - last >= 5: keep.append(d); last = i
    out.append(f'\n== {lab}: {len(ev)} shock days, {len(keep)} after 5-session de-cluster; GDX - beta x GLD, bp')
    for h in (1, 5, 10, 20):
        v = {}
        for d in keep:
            i = C.index.get_loc(d)
            if i + h >= len(C): continue
            b = beta.iloc[i]
            v[d] = ((C.GDX.iloc[i + h] / C.GDX.iloc[i] - 1) - b * (C.GLD.iloc[i + h] / C.GLD.iloc[i] - 1)) * 1e4
        out.append(line(f'h {h}', pd.Series(v)))
    # control: all days, same horizon
base = {}
for h in (5, 20):
    b = beta
    ex = ((C.GDX.shift(-h) / C.GDX - 1) - b * (C.GLD.shift(-h) / C.GLD - 1)) * 1e4
    out.append(line(f'control all days h {h}', ex.dropna()))
print('\n'.join(out)); open('engine/reports/gdx_gld_oil_shock.txt', 'w').write('\n'.join(out) + '\n')
