#!/usr/bin/env python3
"""RSI(14) cross DOWN through 70, bucketed by how many such crosses the name had in the trailing 63 sessions (~90 days,
this one included): 1st, 2nd, 3rd, 4th, 5th+. Question: is the rebound odds better after the 2nd..5th cross than the 1st?
Forward return from the cross-day close at 1w/1mo/3mo: raw mean, P(raw>0), demeaned vs EW-universe, P(dem>0), monthly-panel
t on demeaned. Survivorship-aware (every name with candles incl. delisted), $5 / $5M dollar-volume floors, winsorized,
same setup as rsi_ab_divergence_test.py. ETFs (sector ETFs + SPY/QQQ) reported separately; control = every 10th day.
Run: deck-stack exec backend -- python -u rsi70_cross_count.py"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from collections import defaultdict
from core.models import Candle, Sector
from engine.indicators import rsi

DVOL_FLOOR = 5e6; PRICE_FLOOR = 5.0; WINS = (-100.0, 150.0); LOOK = 63
HZ = {"1w": 5, "1mo": 21, "3mo": 63}
BUCKETS = ["1st", "2nd", "3rd", "4th", "5th+", "control"]

etfs = set(Sector.objects.values_list("etf", flat=True)) | {"SPY", "QQQ"}
names = sorted(t for t in set(Candle.objects.values_list("ticker", flat=True).distinct()) if "." not in t)
print(f"names {len(names)} ({len(etfs)} ETFs)", flush=True)


def _w(x):
    return float(min(max(x, WINS[0]), WINS[1]))


sums = defaultdict(float); cnts = defaultdict(int); cache = {}
for i in range(0, len(names), 300):
    rows = Candle.objects.filter(ticker__in=names[i:i + 300], date__gte="2014-06-01").values_list("ticker", "date", "close", "volume")
    df = pd.DataFrame(list(rows), columns=["ticker", "date", "close", "volume"])
    if df.empty:
        continue
    df["date"] = pd.to_datetime(df["date"]); df["close"] = df["close"].astype(float); df["volume"] = df["volume"].astype(float)
    for tk, g in df.groupby("ticker", sort=False):
        s = g.sort_values("date").set_index("date"); cache[tk] = s
        if tk in etfs:
            continue
        r = s["close"].pct_change(); r = r[(r > -0.9) & (r < 2.0)]
        for d, v in r.items():
            sums[d] += v; cnts[d] += 1
idx = sorted(sums)
ew = (1.0 + pd.Series([sums[d] / cnts[d] if cnts[d] >= 20 else 0.0 for d in idx], index=pd.DatetimeIndex(idx))).cumprod()
print(f"EW index {len(ew)} days; {len(cache)} names", flush=True)

acc = defaultdict(lambda: [0, 0.0, 0, 0.0, 0])   # (grp,bucket,hz,ym)->[n,sum_dem,dem_wins,sum_raw,raw_wins]
for tk, s in cache.items():
    c = s["close"]
    if c.notna().sum() < 300:
        continue
    grp = "etf" if tk in etfs else "stock"
    cv = c.ffill(limit=252).values; base = c.values; n = len(cv)
    bench = ew.reindex(c.index).values
    dead = c.index[-1] < ew.index[-1] - pd.Timedelta(days=10)   # delisted: last bar well before the data end
    dv = (c * s["volume"]).rolling(20, min_periods=10).mean().values
    r = rsi(c, 14)
    cross = ((r < 70) & (r.shift(1) >= 70)).fillna(False)
    nth = cross.astype(int).rolling(LOOK, min_periods=1).sum().values    # crosses in the trailing 63 sessions, this one included
    ctrl = np.arange(n) % 10 == 0
    for k in range(n):
        bks = (["control"] if ctrl[k] else []) + ([BUCKETS[min(int(nth[k]), 5) - 1]] if cross.iat[k] else [])
        if not bks or base[k] <= PRICE_FLOOR or not (dv[k] >= DVOL_FLOOR) or not np.isfinite(bench[k]) or bench[k] <= 0:
            continue
        ym = f"{c.index[k].year}-{c.index[k].month:02d}"
        for hl, h in HZ.items():
            j = k + h
            if j < n:
                cj, bj = cv[j], bench[j]
            else:   # delisted inside the horizon: exit at the last close, cash after (was dropped = survivorship)
                p = ew.index.searchsorted(c.index[k]) + h
                if not dead or p >= len(ew):
                    continue
                cj, bj = cv[n - 1], ew.iat[p]
            if not np.isfinite(cj) or not np.isfinite(bj) or bj <= 0:
                continue
            raw = (cj - base[k]) / base[k] * 100.0
            dem = _w(raw - (bj / bench[k] - 1.0) * 100.0); raw = _w(raw)
            for b in bks:
                a = acc[(grp, b, hl, ym)]
                a[0] += 1; a[1] += dem; a[2] += dem > 0; a[3] += raw; a[4] += raw > 0

panel = defaultdict(dict)
for (g, b, hl, ym), v in acc.items():
    panel[(g, b, hl)][ym] = v
print(f"\n{'grp':6}{'cross':9}{'hz':>5}{'n':>9}{'raw%':>8}{'P(up)':>7}{'dem%':>8}{'P(beat)':>8}{'t':>7}", flush=True)
for g in ("stock", "etf"):
    for hl in HZ:
        for b in BUCKETS:
            m = panel.get((g, b, hl))
            if not m:
                continue
            tn = sum(v[0] for v in m.values())
            step = -(-HZ[hl] // 21)          # an h-day window spans ~h/21 months: t on months >= step apart (non-overlapping)
            mm, lastm = [], -10 ** 9
            for ym in sorted(m):
                mi = int(ym[:4]) * 12 + int(ym[5:7])
                if mi - lastm >= step:
                    mm.append(m[ym][1] / m[ym][0]); lastm = mi
            mm = np.array(mm)
            t = mm.mean() / mm.std(ddof=1) * np.sqrt(len(mm)) if len(mm) > 2 and mm.std() > 0 else float("nan")
            print(f"{g:6}{b:9}{hl:>5}{tn:>9}{sum(v[3] for v in m.values()) / tn:>8.2f}{sum(v[4] for v in m.values()) / tn * 100:>7.1f}"
                  f"{sum(v[1] for v in m.values()) / tn:>8.2f}{sum(v[2] for v in m.values()) / tn * 100:>8.1f}{t:>7.2f}", flush=True)
        print()
