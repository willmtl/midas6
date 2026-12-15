#!/usr/bin/env python3
"""Big-rebound version of rsi70_cross_count.py: after the Nth RSI(14) cross down through 70 in the trailing 63 sessions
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
HZ = {"3mo": 63, "6mo": 126}; TGT = (0.30, 0.40)
BUCKETS = ["1st", "2nd", "3rd", "4th", "5th+"]
VBINS = np.array([0.25, 0.40, 0.60, 0.90, 1.30])     # annualized 63d vol edges

etfs = set(Sector.objects.values_list("etf", flat=True)) | {"SPY", "QQQ"}
names = sorted(t for t in set(Candle.objects.values_list("ticker", flat=True).distinct()) - etfs if "." not in t)
print(f"names {len(names)}", flush=True)

ev = defaultdict(lambda: defaultdict(lambda: np.zeros(3)))   # (bucket,hz)[vbin] -> [n, hit30, hit40]
ct = defaultdict(lambda: defaultdict(lambda: np.zeros(3)))   # hz[vbin] -> control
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
        for hl, h in HZ.items():
            fmax = (c[::-1].rolling(h, min_periods=h).max()[::-1].shift(-1) / c - 1).values  # best close in next h sessions
            for k in range(LOOK, n - h):
                if not (cr[k] or k % 10 == 0) or cv[k] <= PRICE_FLOOR or not (dv[k] >= DVOL_FLOOR) or not vol_ok[k] or not np.isfinite(fmax[k]):
                    continue
                row = np.array([1.0, fmax[k] >= TGT[0], fmax[k] >= TGT[1]])
                if k % 10 == 0:
                    ct[hl][vb[k]] += row
                if cr[k]:
                    ev[(BUCKETS[min(int(nth[k]), 5) - 1], hl)][vb[k]] += row

print(f"\n{'cross':7}{'hz':>5}{'n':>8}{'P(+30%)':>9}{'exp':>7}{'lift':>6}{'P(+40%)':>9}{'exp':>7}{'lift':>6}", flush=True)
for hl in HZ:
    cr_ = {b: v[1:] / v[0] for b, v in ct[hl].items() if v[0]}
    tot = sum(ct[hl].values())
    print(f"{'random':7}{hl:>5}{int(tot[0]):>8}{tot[1] / tot[0] * 100:>9.1f}{'':>13}{tot[2] / tot[0] * 100:>9.1f}")
    for b in BUCKETS:
        m = ev[(b, hl)]
        n_ = sum(v[0] for v in m.values())
        if not n_:
            continue
        act = sum(v[1:] for v in m.values()) / n_
        exp = sum(v[0] * cr_.get(vb_, np.zeros(2)) for vb_, v in m.items()) / n_
        print(f"{b:7}{hl:>5}{int(n_):>8}{act[0] * 100:>9.1f}{exp[0] * 100:>7.1f}{act[0] / exp[0]:>6.2f}"
              f"{act[1] * 100:>9.1f}{exp[1] * 100:>7.1f}{act[1] / exp[1]:>6.2f}", flush=True)
    print()
