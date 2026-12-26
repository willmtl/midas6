#!/usr/bin/env python3
"""SECTOR VALUE ROTATION on each GICS sector's own valuation metrics (user: "build sector rotation using these valuation metrics").
Reads sector_pe_bottom_scan.csv (PIT, chain-linked, cap-weighted multiples; z = log multiple vs the sector's own past).
Each month-end: score = mean z of the metrics that sector is usually valued on (METRICS), hold the K cheapest of the 11
SPDR sectors equal-weight next month. Proxies (no D&A field): EV/EBIT for EV/EBITDA, price/operating cash flow for P/FFO.
Not available: dividend yield, NAV, reserves, pipeline, ARR. Control = the same rule on the scan's uniform comp_z (P/E, fwd P/E, P/B).
Costs COST_BP one way on turnover. Benchmarks: equal-weight 11 sectors, SPY.
Run: deck-stack exec backend -- sh -c 'SCAN_CSV=/app/_in/sector_pe_bottom_scan.csv PX_JSON=/app/_in/monthly_px.json python -u sector_value_rotation.py'"""
import os, json
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from core.models import Candle

METRICS = {"XLC": ["ev_ebit", "pe"], "XLY": ["pe", "ev_ebit"], "XLP": ["pe", "ev_ebit", "p_fcf"],
           "XLE": ["ev_ebit", "p_ocf", "p_fcf"], "XLF": ["pb", "pe"], "XLV": ["pe", "ev_ebit"],
           "XLI": ["ev_ebit", "pe", "p_fcf"], "XLK": ["ps", "pe"], "XLB": ["ev_ebit", "pb"],
           "XLRE": ["p_ocf"], "XLU": ["pe", "ev_ebit"]}
COST = float(os.environ.get("COST_BP", "10")) / 1e4

df = pd.read_csv(os.environ.get("SCAN_CSV", "/app/.data/sector_pe_bottom_scan.csv"), parse_dates=["month"])
df = df[df.etf.isin(METRICS)].drop_duplicates(["month", "etf"])
df["spec_z"] = [r[[f"z_{k}" for k in METRICS[r.etf]]].astype(float).mean() for _, r in df.iterrows()]
etfs = list(METRICS) + ["SPY"]
c = pd.DataFrame(list(Candle.objects.filter(ticker__in=etfs, interval="1d").values_list("ticker", "date", "close")), columns=["t", "d", "c"])
c["d"], c["c"] = pd.to_datetime(c.d), c.c.astype(float)
px = c.pivot_table(index="d", columns="t", values="c").resample("ME").last()
hp = os.environ.get("PX_JSON", "/app/.data/monthly_px.json")  # total-return monthly from 2003 (col 1)
if os.path.exists(hp):
    h = json.load(open(hp))
    px = pd.DataFrame({t: pd.Series({pd.Timestamp(d): v[1] for d, v in h[t].items()}) for t in etfs if h.get(t)}).combine_first(px)
px = px[px.index <= c.d.max()]                   # drop the partial last month
nxt = (px.shift(-1) / px - 1).iloc[:-1]           # return earned in the month after the signal month
ew = nxt[list(METRICS)].mean(axis=1)


def book(col, k, dear=False):  # dear: hold all but the k dearest
    z = df.pivot_table(index="month", columns="etf", values=col).reindex(nxt.index)
    z = z.where(nxt[z.columns].notna())                  # sector must be tradable (XLRE 2015-10, XLC 2018-06)
    ok = z.notna().sum(axis=1) >= 8                       # need most sectors scored
    w = (z.rank(axis=1, method="first", ascending=not dear).le(k) ^ dear).astype(float).where(z.notna().mul(ok, axis=0), 0)
    w = w.div(w.sum(axis=1), axis=0).fillna(0)
    r = (w * nxt[w.columns]).sum(axis=1) - COST * w.diff().abs().sum(axis=1)
    return r[ok], w[ok]


def stats(r, name):
    eq = (1 + r).cumprod()
    cagr = eq.iloc[-1] ** (12 / len(r)) - 1
    return dict(name=name, months=len(r), cagr=100 * cagr, sharpe=r.mean() / r.std() * 12 ** .5, dd=100 * (eq / eq.cummax() - 1).min())


def excess(r, name):
    x = r - ew[r.index]
    half = x.index[len(x) // 2]
    top = x.drop(x.nlargest(5).index)                     # big-win check: excess without its 5 best months
    t = lambda s: s.mean() / s.std() * len(s) ** .5
    return dict(name=name, ex_yr=1200 * x.mean(), t=t(x), hit=100 * (x > 0).mean(), med_m=100 * x.median(),
                h1=1200 * x[x.index < half].mean(), h2=1200 * x[x.index >= half].mean(), ex_no_top5=1200 * top.mean(),
                worst_m=100 * x.min(), best_m=100 * x.max())


pd.set_option("display.width", 220)
rows, exs = [], []
for k in (1, 2, 3, 4):
    for col, lab in (("spec_z", "sector-specific"), ("comp_z", "uniform P/E+fwdP/E+P/B")):
        r, w = book(col, k)
        rows.append(stats(r, f"{lab} cheapest {k}"))
        exs.append(excess(r, f"{lab} cheapest {k}") | dict(turnover=100 * w.diff().abs().sum(axis=1).mean() / 2))
    r, w = book("spec_z", k, dear=True)                  # mirror: drop the k dearest (avoid-expensive book)
    rows.append(stats(r, f"sector-specific ex-dearest {k}"))
    exs.append(excess(r, f"sector-specific ex-dearest {k}") | dict(turnover=100 * w.diff().abs().sum(axis=1).mean() / 2))
idx = pd.Index(book("spec_z", 3)[0].index)
rows += [stats(ew[idx], "equal-weight 11"), stats(nxt.SPY[idx], "SPY")]
print(f"== {idx[0].date()}..{idx[-1].date()} signal months, costs {COST * 1e4:.0f}bp one way, total return")
print(pd.DataFrame(rows).round(2).to_string(index=False))
print("\n== excess vs equal-weight 11 (%/yr unless _m = monthly %); h1/h2 = halves; ex_no_top5 = without the 5 best months")
print(pd.DataFrame(exs).round(2).to_string(index=False))

# information coefficient: does a cheaper score rank next month's sector return? (rank IC per month, then mean / t)
ret_rk = nxt[list(METRICS)].rank(axis=1)
for col in ("spec_z", "comp_z"):
    z = df.pivot_table(index="month", columns="etf", values=col).reindex(nxt.index)
    ic = z.rank(axis=1).corrwith(ret_rk, axis=1, method="pearson").dropna()
    print(f"IC {col}: mean {-ic.mean():+.3f} (positive = cheap outperforms), t {-ic.mean() / ic.std() * len(ic) ** .5:+.2f}, n {len(ic)}")

df.pivot_table(index="month", columns="etf", values="spec_z").to_csv(os.path.join(os.path.dirname(os.environ.get("SCAN_CSV", "/app/.data/x")), "sector_spec_z.csv"))  # for engine/experiments/swing_wheel/cheap_sector_wheel.py
last = df[df.month == df.month.max()].set_index("etf")
print(f"\n== today ({df.month.max().date()}): cheapest first, metric z vs own history")
cols = ["pe", "pb", "ps", "ev_ebit", "p_fcf", "p_ocf", "spec_z", "comp_z"]
last = last[cols].assign(metrics=[" ".join(METRICS[e]) for e in last.index]).sort_values("spec_z")
print(last.round(2).to_string())
# ❌ 2026-12-26 no edge (engine/reports/sector_value_rotation.md): cheapest 4 +2.3%/yr vs equal-weight t 1.70, +0.9% without the
# 5 best months, DD -31% vs -23%; IC +0.027 t 1.06 (uniform comp_z +0.010). Sector-specific ranks slightly better, neither significant.
