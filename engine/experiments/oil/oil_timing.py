"""Oil timing standalone (user 2026-12-26: "futures curve signal" and "we should probably be short oil rn").
A. Futures-curve timing: hold USO / XLE only while backwardated (USO minus USL 63d return > 0, prior close; USO = front month,
   USL = 12-month strip), else bills. USL starts 2007-12. IS 2008-2018, OOS 2019+.
B. "Short oil now": today USO is +93% over 252 sessions, -8% over 63, at its 200d average. Event = first day WTI spot (FRED
   DCOILWTICO, from 1986) is up > X% over 252 sessions and down over 63 (rally rolling over), no event in the prior 63 days.
   Forward WTI return 21 / 63 / 126 sessions; short oil wins if negative. Base rate = all days. Per-event list (no averages
   for the verdict: median, hit rate, drop the best event).
Usage: python -W ignore engine/experiments/oil/oil_timing.py > engine/reports/oil_timing.txt"""
import glob
import numpy as np, pandas as pd
from engine import data as D_

bars = lambda t, s='2006-01-01': (lambda c: c.set_axis(pd.to_datetime(c.index).normalize()))(D_.bars(t, s).adj_close.astype(float))
v = pd.read_parquet(sorted(glob.glob('engine/.cache/fred/DTB3_*.parquet'))[-1]) if glob.glob('engine/.cache/fred/DTB3_*.parquet') else None
sha = lambda r: r.mean() / r.std() * 252 ** .5 if r.std() > 0 else np.nan
cagr = lambda r: (1 + r).prod() ** (252 / len(r)) - 1


def dd(r):
    x = (1 + r).cumprod(); return (x / x.cummax() - 1).min()


print("== A. futures-curve timing (cash leg earns 0: conservative vs bills)")
uso, usl, xle = bars('USO'), bars('USL'), bars('XLE')
ix = uso.index.intersection(usl.index).intersection(xle.index); ix = ix[ix >= '2008-03-01']
crv = (uso.pct_change(63) - usl.pct_change(63)).reindex(ix)
for lbl, th in (('backwardated (>0)', 0), ('backwardated (>+2%)', .02), ('contango only (<-2%)', None)):
    on = (crv > th if th is not None else crv < -.02).shift(1).fillna(False).astype(bool)
    print(f" signal {lbl}: on {on.mean():.0%} of days")
    for t, px in (('USO', uso), ('XLE', xle)):
        r = px.pct_change().reindex(ix).fillna(0)
        for nm, m in (('IS 2008-18', ix < '2019-01-01'), ('OOS 2019+', ix >= '2019-01-01')):
            a, b = r[m], (r * on)[m]
            top = b.sort_values().iloc[:-10]
            print(f"   {t} {nm}: hold CAGR {cagr(a):6.1%} Sh {sha(a):5.2f} DD {dd(a):6.1%} | timed CAGR {cagr(b):6.1%} Sh {sha(b):5.2f} DD {dd(b):6.1%} | timed ex best 10 days Sh {sha(top):5.2f}")

print("\n== B. after a big 1-year oil rally rolls over (WTI spot)")
f = sorted(glob.glob('engine/.cache/fred/DCOILWTICO*'))[0]
w = pd.read_csv(f, index_col=0, parse_dates=True).iloc[:, 0] if f.endswith('csv') else pd.read_parquet(f).iloc[:, 0]
w = pd.to_numeric(w, errors='coerce').dropna(); w = w[w > 0]
print(f" WTI last {w.index[-1].date()} {w.iloc[-1]:.2f}: 252d {w.iloc[-1] / w.iloc[-253] - 1:+.1%}, 63d {w.iloc[-1] / w.iloc[-64] - 1:+.1%}, 21d {w.iloc[-1] / w.iloc[-22] - 1:+.1%}")
fw = {h: w.shift(-h) / w - 1 for h in (21, 63, 126)}
print(" base rate all days: " + ", ".join(f"{h}d median {fw[h].median():+.1%} down {np.mean(fw[h].dropna() < 0):.0%}" for h in fw))
for X in (.4, .6, .8):
    cond = ((w / w.shift(252) - 1) > X) & ((w / w.shift(63) - 1) < 0)
    ev, last = [], None
    for d in w.index[cond]:
        if last is None or (w.index.get_loc(d) - w.index.get_loc(last)) > 63: ev.append(d)
        last = d
    print(f"\n 252d > +{X:.0%} and 63d < 0: {len(ev)} events")
    for d in ev:
        print(f"   {d.date()}  252d {w[d] / w.shift(252)[d] - 1:+5.0%}  fwd " + " ".join(f"{h}d {fw[h][d]:+6.1%}" if pd.notna(fw[h][d]) else f"{h}d   n/a" for h in fw))
    for h in fw:
        x = fw[h].reindex(ev).dropna()
        if len(x):
            xs = x.sort_values()
            print(f"   {h}d: n {len(x)} median {x.median():+.1%} down {np.mean(x < 0):.0%} | drop most-negative event median {xs.iloc[1:].median() if len(x) > 1 else np.nan:+.1%} | pre-2010 n {(x.index < '2010').sum()} median {x[x.index < '2010'].median():+.1%} | 2010+ n {(x.index >= '2010').sum()} median {x[x.index >= '2010'].median():+.1%}")

print("\n== B2. SCO (2x inverse crude ETF, buy-only short oil) held 63 sessions from each 2008+ event, X = 40%")
sco = bars('SCO', '2008-07-01')
cond = ((w / w.shift(252) - 1) > .4) & ((w / w.shift(63) - 1) < 0)
for d in [d for d in w.index[cond] if d >= sco.index[0]][::1]:
    pass
ev, last = [], None
for d in w.index[cond & (w.index >= sco.index[0])]:
    if last is None or (w.index.get_loc(d) - w.index.get_loc(last)) > 63: ev.append(d)
    last = d
for d in ev:
    i = sco.index.searchsorted(d) + 1
    if i + 63 < len(sco): print(f"   enter {sco.index[i].date()} SCO 63d {sco.iloc[i + 63] / sco.iloc[i] - 1:+.1%}, worst along the way {(sco.iloc[i:i + 64] / sco.iloc[i]).min() - 1:+.1%}")
    else: print(f"   enter {sco.index[i].date() if i < len(sco) else d.date()} (open)")
