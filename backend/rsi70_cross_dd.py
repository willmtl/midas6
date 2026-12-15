#!/usr/bin/env python3
"""RSI + DD version of rsi70_cross_big.py: after the Nth RSI(14) cross below 70, buy the first close within 5 sessions that
is >= 10/15/20% under the 63-session high. Control = every first close >= X under the 63d high (any day, no RSI rule), in
the same 63d-vol bin: lift isolates what the RSI cross count adds to a plain dip. Odds best close within 3mo/6mo >= +30/+40%.
Run: deck-stack exec backend -- python -u rsi70_cross_dd.py
Was: Big-rebound version of rsi70_cross_count.py: after the Nth RSI(14) cross down through 70 in the trailing 63 sessions
(1st..5th+), odds the best close within 3mo / 6mo is >= +30% / +40% over the cross-day close. Jumpy names hit +30% more
often anyway, so 'exp' = the rate random days (every 10th day) of the same 63d realized-vol bin would give for the
same events; lift = actual / exp. Stocks incl. delisted, 2014-06+, $5 / $5M floors.
Run: deck-stack exec backend -- python -u rsi70_cross_big.py"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from collections import defaultdict
from core.models import Candle, Sector
from engine.indicators import rsi

DVOL_FLOOR = 5e6; PRICE_FLOOR = 5.0; LOOK = 63
HZ = {"3mo": 63, "6mo": 126}; TGT = (0.30, 0.40); DDS = (0.10, 0.15, 0.20); WK = 5
BUCKETS = ["1st", "2nd", "3rd", "4th", "5th+"]
VBINS = np.array([0.25, 0.40, 0.60, 0.90, 1.30])     # annualized 63d vol edges

etfs = set(Sector.objects.values_list("etf", flat=True)) | {"SPY", "QQQ"}
names = sorted(t for t in set(Candle.objects.values_list("ticker", flat=True).distinct()) - etfs if "." not in t)
print(f"names {len(names)}", flush=True)

ev = defaultdict(lambda: defaultdict(lambda: np.zeros(3)))   # (bucket,hz)[vbin] -> [n, hit30, hit40]
ct = defaultdict(lambda: defaultdict(lambda: np.zeros(3)))   # (dd,hz)[vbin] -> control
for i in range(0, len(names), 300):
    rows = Candle.objects.filter(ticker__in=names[i:i + 300], date__gte="2014-06-01").values_list("ticker", "date", "close", "volume")
    df = pd.DataFrame(list(rows), columns=["ticker", "date", "close", "volume"])
    if df.empty:
        continue
    df["close"] = df["close"].astype(float); df["volume"] = df["volume"].astype(float)
    for tk, g in df.groupby("ticker", sort=False):
        g = g.sort_values("date"); c = g["close"].reset_index(drop=True)
        n = len(c)
        if c.notna().sum() < 300:
            continue
        r = rsi(c, 14)
        cross = ((r.shift(1) >= 70) & (r < 70)).fillna(False)
        nth = cross.astype(int).rolling(LOOK, min_periods=1).sum().values
        vb = np.digitize((np.log(c).diff().rolling(LOOK).std() * np.sqrt(252)).values, VBINS)
        vol_ok = np.isfinite(np.log(c).diff().rolling(LOOK).std().values)
        dv = (c * g["volume"].reset_index(drop=True)).rolling(20).mean().values
        cv = c.values; cr = cross.values
        dd = (c / c.rolling(LOOK, min_periods=1).max() - 1).values
        for hl, h in HZ.items():
            fmax = (c[::-1].rolling(h, min_periods=h).max()[::-1].shift(-1) / c - 1).values  # best close in next h sessions
            ok = lambda k: cv[k] > PRICE_FLOOR and dv[k] >= DVOL_FLOOR and vol_ok[k] and np.isfinite(fmax[k])
            row = lambda k: np.array([1.0, fmax[k] >= TGT[0], fmax[k] >= TGT[1]])
            for x in DDS:
                first = np.r_[False, (dd[1:] <= -x) & (dd[:-1] > -x)]        # first close X under the 63d high
                for k in np.where(first[LOOK:n - h])[0] + LOOK:
                    if ok(k):
                        ct[(x, hl)][vb[k]] += row(k)
                for k in np.where(cr[LOOK:n - h - WK])[0] + LOOK:
                    j = next((j for j in range(k + 1, k + WK + 1) if dd[j] <= -x), None)
                    if j is not None and ok(j):
                        ev[(BUCKETS[min(int(nth[k]), 5) - 1], x, hl)][vb[j]] += row(j)

print(f"\n{'cross':7}{'dd':>4}{'hz':>5}{'n':>7}{'P(+30%)':>9}{'exp':>7}{'lift':>6}{'P(+40%)':>9}{'exp':>7}{'lift':>6}", flush=True)
for hl in HZ:
    for x in DDS:
        cr_ = {b: v[1:] / v[0] for b, v in ct[(x, hl)].items() if v[0]}
        tot = sum(ct[(x, hl)].values())
        print(f"{'any dip':7}{x * 100:>4.0f}{hl:>5}{int(tot[0]):>7}{tot[1] / tot[0] * 100:>9.1f}{'':>13}{tot[2] / tot[0] * 100:>9.1f}")
        for b in BUCKETS:
            m = ev[(b, x, hl)]
            n_ = sum(v[0] for v in m.values())
            if not n_:
                continue
            act = sum(v[1:] for v in m.values()) / n_
            exp = sum(v[0] * cr_.get(vb_, np.zeros(2)) for vb_, v in m.items()) / n_
            print(f"{b:7}{x * 100:>4.0f}{hl:>5}{int(n_):>7}{act[0] * 100:>9.1f}{exp[0] * 100:>7.1f}{act[0] / exp[0]:>6.2f}"
                  f"{act[1] * 100:>9.1f}{exp[1] * 100:>7.1f}{act[1] / exp[1]:>6.2f}", flush=True)
        print()
