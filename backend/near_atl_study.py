#!/usr/bin/env python3
"""NEAR ALL-TIME LOW (user: "if you invest in a sector that is about 10% close to all time low or a commodity what happens").
Signal: month-end total-return close <= (1 + BAND) x the running all-time low (incl. that month, no lookahead), >= 36 months
of history. Sectors = the scan's sector/theme ETFs (monthly_px.json); commodities = commodity ETFs/ETNs (EODHD monthly).
Per group: forward 3/6/12m return of signal months vs all months of the same group and vs SPY, plus a monthly book holding
every near-low asset for the next month vs the group equal-weight.
Run: deck-stack exec backend -- sh -c 'DATA_IN=/app/_in python -u near_atl_study.py'"""
import os, json, csv
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from api.tasks import _eodhd_get

DATA_IN, BAND, MIN_HIST = os.environ.get("DATA_IN", "/app/.data"), float(os.environ.get("BAND", "0.10")), 36
COMMOD = ["GLD", "SLV", "PPLT", "PALL", "USO", "BNO", "UNG", "UGA", "DBA", "DBC", "DBB", "DBO", "DBP", "CPER", "CORN",
          "WEAT", "SOYB", "CANE", "URA", "GSG"]
h = json.load(open(f"{DATA_IN}/monthly_px.json"))
sectors = sorted({r["etf"] for r in csv.DictReader(open(f"{DATA_IN}/sector_pe_bottom_scan.csv")) if r["etf"] != "-"} & set(h) - set(COMMOD))
px = {t: pd.Series({pd.Timestamp(d): v[1] for d, v in h[t].items()}) for t in sectors + ["SPY"]}
for t in COMMOD:
    bars = _eodhd_get(f"eod/{t}.US", period="m", **{"from": "1990-01-01"}) or []
    px[t] = pd.Series({pd.Timestamp(b["date"]) + pd.offsets.MonthEnd(0): b["adjusted_close"] for b in bars if b.get("adjusted_close")})
px = pd.DataFrame(px).sort_index().iloc[:-1]           # drop the running (partial) month
px = px.where(px > 0)
calm = [t for t in sectors if (px[t].pct_change().std() * 12 ** 0.5) < 0.08]   # cash/bond funds (BIL, SHV...) sit at their low
print("dropped (vol < 8%/yr, cash/bond):", calm)
sectors = [t for t in sectors if t not in calm]
low = px.cummin()
near = (px <= (1 + BAND) * low) & (px.notna().cumsum() >= MIN_HIST)
fwd = {k: px.shift(-k) / px - 1 for k in (3, 6, 12)}
nxt = px.shift(-1) / px - 1
print(f"months {px.index[0].date()}..{px.index[-1].date()}  band {BAND:.0%} above the running all-time low, >= {MIN_HIST} months history\n")

for name, g in (("SECTORS", [t for t in sectors if t != "SPY"]), ("COMMODITIES", [t for t in COMMOD if px[t].notna().any()])):
    sig = near[g]
    first = sig & ~sig.shift(1, fill_value=False)        # first month of each near-low streak = one episode
    print(f"== {name}: {len(g)} ETFs, {int(sig.sum().sum())} near-low ETF-months, {int(first.sum().sum())} episodes, "
          f"{(sig.any()).sum()} ETFs ever near their low")
    rows = []
    for k, f in fwd.items():
        f = f[g]
        ok = f.notna()
        ev, base, epi = f[sig & ok].stack().dropna(), f[ok & (px[g].notna().cumsum() >= MIN_HIST)].stack().dropna(), f[first & ok].stack().dropna()
        spy = fwd[k]["SPY"]
        ev_spy = (f.sub(spy, axis=0))[sig & ok].stack().dropna()
        rows.append(dict(h=f"{k}m", n=len(ev), mean=ev.mean() * 100, median=ev.median() * 100, hit=(ev > 0).mean() * 100,
                         all_mean=base.mean() * 100, vs_spy=ev_spy.mean() * 100, epi_n=len(epi), epi_mean=epi.mean() * 100,
                         epi_median=epi.median() * 100))
    print(pd.DataFrame(rows).set_index("h").round(1).to_string())
    book = nxt[g].where(sig).mean(axis=1)
    ew = nxt[g].where(px[g].notna().cumsum() >= MIN_HIST).mean(axis=1)
    ex = (book - ew).dropna()
    t = ex.mean() / ex.std() * np.sqrt(len(ex)) if len(ex) > 2 else np.nan
    print(f"monthly book (hold all near-low ETFs next month) vs group equal-weight: {ex.mean() * 1200:+.1f}%/yr t {t:.2f} "
          f"({len(ex)} months), vs SPY {(book - nxt.SPY).dropna().mean() * 1200:+.1f}%/yr")
    last = near[g].iloc[-1]
    print("near the low now:", ", ".join(f"{t} ({px[t].iloc[-1] / low[t].iloc[-1] - 1:+.0%})" for t in last[last].index) or "none")
    per = []
    for t in g:
        e = fwd[12][t][first[t]].dropna()
        if len(e):
            per.append((t, len(e), e.mean() * 100, (e > 0).mean() * 100))
    per = pd.DataFrame(per, columns=["etf", "episodes", "fwd12_mean", "hit"]).sort_values("episodes", ascending=False)
    print("per ETF, 12m after each episode start (most episodes first):\n" + per.head(12).round(1).to_string(index=False) + "\n")
