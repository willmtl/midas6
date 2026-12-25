"""Sharpe-3 round 48: QQQ noise-band momentum (engine/reports/noise_band_QQQ.pkl, 1x hourly 'r', 1 bp a side; log: mix diversifier, positive
every year) added to the reference mix with and without the stock offering + reverse split (10% stop) short sleeve (log 215).
Both sleeves scaled to 10% IS vol; weights picked on IS, read OOS. Tail checks: sleeve without its best 5% of events, noise band without its top 5% of days."""
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
import numpy as np, pandas as pd
from django.db import connection
src = open("sharpe3_round44b.py").read()
exec(src[src.index("p4 = "):src.index("for f, k in")])
D = pd.read_pickle("engine/reports/noise_band_QQQ.pkl"); D.index = pd.to_datetime(D.index)
print("noise band columns", list(D.columns), D.index.min().date(), D.index.max().date())
n = D["r"].reindex(p4.index).fillna(0)
nz = lambda s: s * .1 / (s[I].std() * 252 ** .5)
N, Nt = nz(n), nz(n.where(n < n[n != 0].quantile(.95), 0))
ev = pd.concat([pd.read_parquet(f"_{g}_events_raw.parquet") for g in ("atm", "rsplitstop100")], axis=1)
ev.columns = range(ev.shape[1]); ev.index = pd.to_datetime(ev.index)
X, Xt = sleeve(ev), sleeve(ev[ev.columns[ev.sum() < ev.sum().quantile(.95)]])
print(f"reference IS {sr(base[I]):.2f} OOS {sr(base[O]):.2f} no-10-best {nb(base[O]):.2f}; noise band alone IS {sr(n[I]):.2f} OOS {sr(n[O]):.2f}, corr with ref {n.corr(base):.2f}, with short sleeve {n.corr(X):.2f}")
G = [round(v, 1) for v in np.arange(0, 1.01, .1)]
def best(xs):   # IS-best weights for base + sum w_i x_i
    return max(((a, b) for a in G for b in G), key=lambda w: sr((base + w[0] * xs[0] + w[1] * xs[1])[I]))
def line(nm, w, xs):
    b = base + w[0] * xs[0] + w[1] * xs[1]
    print(f"{nm:52} w short {w[0]} noise {w[1]}: IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f} 2025+ {sr(b['2025':]):.2f} by year {({y: round(sr(g), 2) for y, g in b.groupby(b.index.year)})}")
for nm, xs in (("noise band only", (X * 0, N)), ("short sleeve + noise band", (X, N))):
    w = best(xs); line(nm, w, xs)
    line("  same w, short sleeve without best 5% events", w, (Xt, N))
    line("  same w, noise band without top 5% days", w, (X, Nt))
    line("  same w, both tails removed", w, (Xt, Nt))
    for ww in ((w[0], .3), (w[0], .5)):
        line("  fixed", ww, xs)
w = best((Xt, Nt)); line("IS-picked on both tails removed", w, (Xt, Nt))
