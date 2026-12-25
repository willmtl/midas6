"""Buy the first month-end a stock's P/E z-score (pe_zscore.py) reaches a level; hold 1/3/6/12 months, or until z is back at -1 / 0
(24-month cap). Excess = minus the equal-weight S&P 500 members with a z, same months. One position per episode: re-arms once z > -1.
Members only, no costs. t on calendar-quarter means of the entry date (12m holds overlap, so t is too high there).
  python -I engine/experiments/pe_z_levels.py engine/.cache/pe_z"""
import json, os, sys
import numpy as np
import pandas as pd

P = sys.argv[1]; pk = pd.read_pickle(f'{P}/z_panel.pkl'); Z, ZN, M = pk['Z'], pk['ZN'], pk['M']
D = {}
for t in Z.columns:
    f = f'{P}/d1/{t}.json'
    if os.path.exists(f): j = json.load(open(f)); D[t] = pd.Series(j['a'], pd.to_datetime(j['t'], unit='s').normalize(), dtype=float).dropna().groupby(level=0).last().resample('ME').last()
A = pd.DataFrame(D).reindex(Z.index).loc[:'2026-11']; Z, ZN, M = (q.reindex(index=A.index, columns=A.columns) for q in (Z, ZN, M)); n = len(A)
R = A.pct_change(fill_method=None); U = (1 + R.where((M & Z.notna()).shift(1, fill_value=False)).mean(axis=1).fillna(0)).cumprod().values; V = A.values; ix = A.index


def entries(z, lv, sign=-1):
    o = []; v = z.values * -sign; m = M.values   # sign -1: buy when z <= lv; +1 mirrors for expensive
    for c in range(v.shape[1]):
        armed = True
        for i in range(n):
            x = v[i, c]
            if np.isnan(x): continue
            if x > -1: armed = True
            if armed and x <= -abs(lv) and m[i, c] and ix[i] >= pd.Timestamp('2013-01-31') and np.isfinite(V[i, c]): o.append((i, c)); armed = False
    return o


def stat(x, d):
    x = pd.Series(x, d).dropna()
    if len(x) < 8: return f'n{len(x)} too few'
    q = x.groupby(x.index.to_period('Q')).mean(); t = x.mean() / (q.std() / len(q) ** .5); a, b = x[x.index < '2020'], x[x.index >= '2020']; s = x.sort_values()
    return f'{x.mean() * 100:+5.1f}% med {x.median() * 100:+5.1f} beat {(x > 0).mean() * 100:3.0f}% t{t:+4.1f} [{a.mean() * 100:+5.1f} n{len(a)} | {b.mean() * 100:+5.1f} n{len(b)}] ex-top5% {s.iloc[:-max(1, len(s) // 20)].mean() * 100:+.1f}%'


def fwd(e, h): return [(V[i + h, c] / V[i, c] - U[i + h] / U[i]) if i + h < n else np.nan for i, c in e]


both = pd.DataFrame(np.where(Z.notna() & ZN.notna(), np.maximum(Z, ZN), np.nan), A.index, A.columns)
for nm, z in (('P/E z', Z), ('both P/E measures (one-off proof)', both)):
    print(f'=== {nm}: excess vs average stock  [to 2019 | 2020+]')
    for lv in (-1, -1.5, -2, -2.5, -3):
        e = entries(z, lv); d = ix[[i for i, _ in e]]; print(f'z <= {lv}: {len(e)} buys, {len(e) / 14:.0f} a year, busiest quarter {pd.Series(d).dt.to_period("Q").value_counts().iloc[:3].to_dict() if len(e) else ""}')
        for h in (1, 3, 6, 12): print(f'   {h:2d}m {stat(fwd(e, h), d)}')
        for tg in (-1, 0):
            x, hold, dn, hit = [], [], [], []
            for i, c in e:
                k = next((j for j in range(i + 1, min(i + 25, n)) if z.values[j, c] >= tg), None); j = k if k is not None else min(i + 24, n - 1)
                if (k is None and i + 24 >= n) or not np.isfinite(V[j, c]): continue
                x.append((i, V[j, c] / V[i, c] - U[j] / U[i])); hold.append(j - i); hit.append(k is not None); dn.append(np.nanmin(V[i:j + 1, c]) / V[i, c] - 1)
            if len(x) > 8: print(f'   sell at z {tg:+d}: {stat([v for _, v in x], ix[[i for i, _ in x]])} | median hold {np.median(hold):.0f}m, reached {np.mean(hit) * 100:.0f}% in 24m, median worst dip {np.median(dn) * 100:.0f}%')
e = entries(Z, -3); print('\n=== every z <= -3 buy: ticker, month, 12m return, excess'); print('  '.join(f"{A.columns[c]} {ix[i]:%y-%m} " + (f"{(V[i + 12, c] / V[i, c] - 1) * 100:+.0f}/{(V[i + 12, c] / V[i, c] - U[i + 12] / U[i]) * 100:+.0f}" if i + 12 < n else 'open') for i, c in sorted(e)))
ok = [(i, c) for i, c in e if i + 12 < n]; rng = np.random.default_rng(0); real = np.nanmean(fwd(ok, 12)); pool = {i: np.flatnonzero(M.values[i] & np.isfinite(Z.values[i]) & np.isfinite(V[i]) & np.isfinite(V[i + 12])) for i, _ in ok}
for lv in (-2, -2.5, -3):
    ok = [(i, c) for i, c in entries(Z, lv) if i + 12 < n]; pool = {i: np.flatnonzero(M.values[i] & np.isfinite(Z.values[i]) & np.isfinite(V[i]) & np.isfinite(V[i + 12])) for i, _ in ok}; real = np.nanmean(fwd(ok, 12)); dr = [np.mean([V[i + 12, c] / V[i, c] - U[i + 12] / U[i] for i, c in ((i, rng.choice(pool[i])) for i, _ in ok)]) for _ in range(400)]; print(f'z <= {lv}, 12m: {real * 100:+.1f}% vs random members on the same dates {np.mean(dr) * 100:+.1f}%, p {np.mean(np.array(dr) >= real):.3f}')
print('mirror, expensive z >= +2 / +3, 12m:', stat(fwd(entries(Z, 2, 1), 12), ix[[i for i, _ in entries(Z, 2, 1)]]), '||', stat(fwd(entries(Z, 3, 1), 12), ix[[i for i, _ in entries(Z, 3, 1)]]))
