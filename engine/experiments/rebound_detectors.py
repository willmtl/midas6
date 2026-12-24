"""User 2026-12-18 "prove it": check the rebound-detector table (lag after the low, false signals) on data.
Detectors (cooldown 20 sessions): VIX reversal (20d VIX max >= 30, close <= 0.8x that max); follow-through day (QQQ low of last
25 sessions <= -10% from its 252d high, >= 4 sessions after that low, +1.5% on more volume than the prior day); off the low
(60d low <= -15% from 252d high, close >= 1.08x that low); breadth thrust and 90% up day on a top-500 proxy 2017+ (no NYSE data):
10d EMA of advancing share from < 0.40 to > 0.615 within 10 days; up-volume share >= 0.90 within 10 days after one <= 0.10.
Per signal: lag = sessions since the prior 60d low, missed = % QQQ rose from that low, held = no close below that low in the
next 60 sessions, fwd 20/60d QQQ % vs a baseline of all days with QQQ >= 10% below its 252d high.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/rebound_detectors.py"""
import numpy as np
import pandas as pd
from engine import data

import os
LONG = os.environ.get('LONG')   # LONG=1: Nasdaq Composite 1990+ (bars cache starts 2016-12), no volume
if LONG:
    c = pd.read_csv('engine/.cache/fred/NASDAQCOM.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna()['1989':]
    v = pd.Series(np.arange(len(c)), c.index, dtype=float)   # rising: follow-through day without the volume condition
else:
    q = data.bars('QQQ', '1999-01-01')
    c, v = q.adj_close, q.volume
vix = pd.read_csv('engine/.cache/fred/VIXCLS.csv', index_col=0, parse_dates=True, na_values='.').iloc[:, 0].dropna().reindex(c.index).ffill().shift()   # prior close: VIX closes at 16:15, after the 16:00 signal
dd = c / c.rolling(252, min_periods=20).max() - 1
lo60 = c.rolling(60).min()
f20, f60 = c.shift(-20) / c - 1, c.shift(-60) / c - 1
print(f"QQQ {c.index[0].date()} to {c.index[-1].date()}")


def cool(m, n=20):
    out, last = [], -n
    for i in np.flatnonzero(m.fillna(False).to_numpy()):
        if i - last >= n:
            out.append(m.index[i]); last = i
    return pd.DatetimeIndex(out)


def detect():
    vm = vix.rolling(20).max()
    s = {"VIX reversal": cool((vm >= 30) & (vix <= 0.8 * vm))}
    lo25 = c.rolling(25).min()
    since = pd.Series([0] * len(c), c.index)
    arg = c.rolling(25).apply(lambda x: 24 - x.argmin(), raw=True)
    s["Follow-through day"] = cool((lo25 / c.rolling(252, min_periods=20).max().shift(0) - 1 <= -0.10) & (arg >= 4)
                                   & (c.pct_change() >= 0.015) & (v > v.shift(1)))
    s["Off the low 8%"] = cool((lo60 / c.rolling(252, min_periods=20).max() - 1 <= -0.15) & (c >= 1.08 * lo60))
    return s


def table(sigs, start=None, end=None):
    base = dd.le(-0.10) & (c.index >= (start or c.index[0])) & (c.index <= (end or c.index[-1]))
    rows = {}
    for k, ix in sigs.items():
        ix = ix[(ix >= (start or c.index[0])) & (ix <= (end or c.index[-1]))]
        ix = ix[ix >= start] if start else ix
        ix = ix[ix.isin(c.index) & (c.index.get_indexer(ix) >= 60)]
        r = []
        for d in ix:
            i = c.index.get_loc(d); w = c.iloc[i - 59:i + 1]; L = w.min()
            fut = c.iloc[i + 1:i + 61]
            r.append(dict(lag=59 - w.to_numpy().argmin(), missed=(c.iloc[i] / L - 1) * 100,
                          held=bool((fut > L).all()) if len(fut) == 60 else np.nan, f20=f20.get(d) * 100, f60=f60.get(d) * 100))
        r = pd.DataFrame(r)
        if r.empty: continue
        b60 = f60[base].dropna() * 100
        r["pos"] = c.index.get_indexer(ix)
        keep, nxt = [], -1
        for j, p in enumerate(r.pos):                                # t on non-overlapping 60d windows (cooldown is only 20)
            if p >= nxt:
                keep.append(j); nxt = p + 60
        x = r.f60.iloc[keep].dropna()
        t = (x.mean() - b60.mean()) / (x.std(ddof=1) / np.sqrt(len(x))) if len(x) > 2 else np.nan
        rows[k] = dict(n=len(r), held_pct=r.held.mean() * 100, lag_med=r.lag.median(), missed_med=r.missed.median(),
                       fwd20=r.f20.mean(), fwd60=r.f60.mean(), base60=b60.mean(), t_vs_base=t)
    print(pd.DataFrame(rows).T.round(2).to_string())


S = detect()
for a, b in ((None, None), ('2000-01-01', '2008-12-31'), ('2009-01-01', '2019-12-31'), ('2020-01-01', None)):
    print(f"\n== signals {a or 'start'} to {b or 'end'} ==")
    table(S, a, b)

# major bottoms (drawdowns >= 15%): first signal of each detector within 120 sessions after the low
peak, eps, i0 = c.cummax(), [], None
under = c < peak
for d, u in under.items():
    if u and i0 is None: i0 = d
    if not u and i0 is not None:
        seg = c[i0:d]; eps.append((seg.idxmin(), seg.min() / peak[seg.idxmin()] - 1)); i0 = None
if i0 is not None:
    seg = c[i0:]; eps.append((seg.idxmin(), seg.min() / peak[seg.idxmin()] - 1))


def per_bottom(S):
    out = []
    for low, depth in eps:
        if depth > -0.15: continue
        r = {"low": low.date(), "depth %": round(depth * 100, 1)}
        li = c.index.get_loc(low)
        for k, ix in S.items():
            after = ix[(ix > low) & (ix <= c.index[min(li + 120, len(c) - 1)])]
            r[k] = (f"{c.index.get_loc(after[0]) - li}d +{(c[after[0]] / c[low] - 1) * 100:.0f}%" if len(after) else "-")
        before = {k: int(((ix > c.index[max(li - 120, 0)]) & (ix < low)).sum()) for k, ix in S.items()}
        r["false before low"] = "/".join(str(n) for n in before.values())
        out.append(r)
    print(pd.DataFrame(out).to_string(index=False))


print("\n== bottoms >= 15%: sessions after the low / QQQ gain from low at first signal; false = signals in the 120 sessions before the low ==")
per_bottom(S)

if LONG:
    raise SystemExit
# breadth proxy 2017+ (top 500 by dollar volume, breadth_washout.py loader)
from engine.experiments.auditor_scan import prices
src = open('engine/experiments/breadth_washout.py').read()
exec(src[src.index('TOP, D ='):src.index('br = (c > c.rolling(50)')].replace('c = P[', 'cc = P[').replace('r = c.pct_change', 'rr = cc.pct_change')
     .replace('live = P[\'live\'].reindex(c.index)', "live = P['live'].reindex(cc.index)").replace('reindex(c.index)', 'reindex(cc.index)')
     .replace('rm = r.where', 'rm = rr.where').replace('mon = c.index', 'mon = cc.index'))
up = (rr > 0).where(live & rr.notna()).mean(1); dn = (rr < 0).where(live & rr.notna())
vol = P['v'].reindex(cc.index).where(live)
upv = vol.where(rr > 0).sum(1) / vol.where(rr.notna()).sum(1)
ema = up.ewm(span=10, adjust=False).mean()
bt_ = (ema > 0.615) & (ema.rolling(10).min() < 0.40)
nd = upv.le(0.10).rolling(10, min_periods=1).max().astype(bool)
S2 = {**{k: ix[ix >= '2017-03-01'] for k, ix in S.items()},
      "Breadth thrust (proxy)": cool(bt_.reindex(c.index).fillna(False)), "90% up day (proxy)": cool(((upv >= 0.90) & nd).reindex(c.index).fillna(False))}
print(f"\n== 2017+ incl. breadth proxies; up-volume >= 90% days {int((upv >= .9).sum())}, <= 10% days {int((upv <= .1).sum())}, ema max {ema.max():.2f} min {ema.min():.2f} ==")
table(S2, '2017-03-01')
eps = [e for e in eps if e[0] >= pd.Timestamp('2017-06-01')]
per_bottom(S2)
