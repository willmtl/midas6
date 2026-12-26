"""Ideas 326-338 / 348-354 (engine/reports/new_ideas_2026-12-27.md), 2026-12-27: shares-leg signal features and entry variants.
Same loop as backend/swing_dump.py (PIT top-100, swing_scanner.scan BUY 2nd-dip rules, +20% / 21 sessions / no stop), but the scan runs
with day=.025 so 2.5-4% days are kept too (flag `base` = the live trigger, ret >= max(4%, 1.5 x 60-day sd)). One row per signal and
entry variant: pb3 (live pullback10: close <= 0.97 x signal close within 10 sessions), atr0.75 / atr1.0 / atr1.25 (close <= signal
close - k x ATR(14) within 10 sessions), plus signal-day features (volume ratio, close location, QQQ return and 60-day beta, gap share,
252-day range position, day+1 midpoint hold) and pullback features (mean pullback volume / signal-day volume, sessions to arm).
Rows without an entry are kept (entry 'none') for same-day breadth counts. Writes engine/.cache/ideas100d_swing_feat.csv.
  deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/swing_feat.py"""
import os
import numpy as np
import pandas as pd
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
from core.models import Candle
from exits import bracket, days
from swing_scanner import scan, pit_top

top = pit_top(100)
names = sorted(set().union(*top.values()) | {"QQQ"})
C = pd.DataFrame(list(Candle.objects.filter(ticker__in=names, interval="1d").values_list("ticker", "date", "open", "high", "low", "close", "volume")),
                 columns=["t", "d", "o", "h", "l", "c", "v"])
Q = C[C.t == "QQQ"].set_index(pd.to_datetime(C[C.t == "QQQ"].d)).c.astype(float).sort_index()
qr = Q.pct_change()
first = lambda js, f: next((j for j in js if j + 22 <= len(f[0]) and f[1](j)), None)
rows = []
for t, b in C[C.t != "QQQ"].groupby("t"):
    b = b.sort_values("d").set_index(pd.to_datetime(b.d.sort_values()).values).astype({k: float for k in "ohlcv"})
    c0 = b.c
    nreal = len(b)
    if b.index[-1] < Q.index[-1] - pd.Timedelta(days=10):
        b = pd.concat([b, pd.DataFrame({**{k: b.c.iloc[-1] for k in "ohlc"}, 'v': 0.}, index=Q.index[Q.index > b.index[-1]][:63])])
    o, h, l, c, v = b.o.values, b.h.values, b.l.values, b.c.values, b.v.values
    ret = c0 / c0.shift() - 1
    sd = ret.rolling(60).std().shift().values
    tr = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1]); tr = np.r_[h[0] - l[0], tr]
    atr = pd.Series(tr).rolling(14).mean().values
    qrb = qr.reindex(b.index).values
    for d, _, k, dd, rr, rt in scan(t, c0, len(c0), day=.025):
        if '% day' not in k:
            continue
        s = b.index.get_loc(pd.Timestamp(d))
        if d.year < 2017 or s < 252 or s + 32 > len(b) or t not in top.get(d.year, ()):
            continue
        rs_, qs_ = ret.values[s - 60:s], qrb[s - 60:s]
        ok = ~(np.isnan(rs_) | np.isnan(qs_))
        beta = np.cov(rs_[ok], qs_[ok])[0, 1] / np.var(qs_[ok], ddof=1) if ok.sum() > 30 else 1.
        rng = h[s - 251:s + 1].max() - l[s - 251:s + 1].min()
        f = dict(t=t, rule=k, sig=b.index[s].date(), dd=dd, rsi=rr, ret=rt, sd60=sd[s], base=bool(rt >= max(.04, 1.5 * sd[s])),
                 vr=v[s] / v[s - 50:s].mean() if v[s - 50:s].mean() > 0 else np.nan, cl=(c[s] - l[s]) / (h[s] - l[s]) if h[s] > l[s] else np.nan,
                 qret=qrb[s], beta=beta, gap=(o[s] / c[s - 1] - 1) / rt, rpos=(c[s] - l[s - 251:s + 1].min()) / rng if rng > 0 else np.nan,
                 hold1=bool(c[s + 1] >= (h[s] + l[s]) / 2), atr=atr[s] / c[s])
        ent = {'pb3': first(range(s + 1, s + 11), (c, lambda j: c[j] <= .97 * c[s]))}
        for kk in (.75, 1., 1.25):
            ent[f'atr{kk}'] = first(range(s + 1, s + 11), (c, lambda j: c[j] <= c[s] - kk * atr[s]))
        got = False
        for e, i in ent.items():
            if i is None or i + 1 >= len(c0):
                continue
            got = True
            n = days(o, h, l, i, 21, .2, -9)
            rows.append({**f, 'entry': e, 'arm': b.index[i].date(), 'speed': i - s, 'pbv': v[s + 1:i + 1].mean() / v[s] if v[s] > 0 else np.nan,
                         'd_in': b.index[i + 1].date(), 'd_out': b.index[i + n].date(), 'r': bracket(o, h, l, c, i, 21, .2, -9),
                         'path': " ".join(f"{x:.5f}" for x in c[i + 1:i + n + 1] / o[i + 1])})
        if not got:
            rows.append({**f, 'entry': 'none'})
OUT = "engine/.cache/ideas100d_swing_feat.csv"
pd.DataFrame(rows).sort_values(['sig', 't']).to_csv(OUT + ".tmp", index=False)
os.replace(OUT + ".tmp", OUT)
df = pd.DataFrame(rows)
print(len(df), df.groupby(['entry', 'base']).size().to_dict())
