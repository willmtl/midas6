#!/usr/bin/env python3
"""BACKTEST of the sector P/E bottom signal (user: "historically has this been true tho you should backtest that logic").
Reads sector_pe_bottom_scan.csv (comp_z, px_sh per sector-month, PIT) and re-derives the signal for a grid of thresholds.
Portfolio: at each month-end hold, equal-weight, every sector ETF whose signal fired in the last HOLD months; next-month
return minus the equal-weight basket of all sector ETFs (excess) and vs SPY. Monthly returns do not overlap -> plain t-stat.
FREQ=W-FRI with SCAN_CSV = the weekly scan: weekly rebalance, same month-based windows.
❌ WEEKLY REFUTED 2026-12-12 (deployed rule, hold 6m): monthly +9.6%/yr t 2.38 -> weekly +2.2%/yr t 0.56, hit 63->49%;
weekly z wiggles fire the 0.25 turn on noise (avg 8 ETFs held vs 5.6). Same rule checked every 4th week at the 4 offsets:
hold 6m +4.9..+9.6%/yr (month-end is the best offset -> part of the monthly number is timing luck), hold 3m +8.9..+11.7% (steadier).
Run: deck-stack exec backend -- sh -c 'SCAN_CSV=/app/_s.csv python -u sector_bottom_backtest.py'"""
import os, itertools
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from core.models import Candle

FREQ = os.environ.get("FREQ", "ME")  # "W-FRI" = weekly; windows stay in months, P() converts them to periods
PER, PY = {"ME": "M"}.get(FREQ, FREQ), (12 if FREQ == "ME" else 52)
P = lambda months: round(months * PY / 12)

df = pd.read_csv(os.environ.get("SCAN_CSV", "/app/.data/sector_pe_bottom_scan.csv"), parse_dates=["month"])
df = df[df.etf != "-"].sort_values("month")
df = df[df.etf.isin(set(Candle.objects.filter(ticker__in=list(set(df.etf)), interval="1d").values_list("ticker", flat=True).distinct()))]
etfs = sorted(set(df.etf) | {"SPY"})
c = pd.DataFrame(list(Candle.objects.filter(ticker__in=etfs, interval="1d").values_list("ticker", "date", "close")),
                 columns=["t", "d", "c"])
c["d"], c["c"] = pd.to_datetime(c.d), c.c.astype(float)
px = c.pivot_table(index="d", columns="t", values="c").resample(FREQ).last()
nxt = px.shift(-1) / px - 1                       # return earned in the month after the signal month
bench = nxt.drop(columns="SPY").mean(axis=1)      # equal-weight all sector ETFs, same as the scan's rel columns
cz = df.pivot_table(index="month", columns="sector", values="comp_z")
ps = df.pivot_table(index="month", columns="sector", values="px_sh")
etf_of = df.drop_duplicates("sector").set_index("sector").etf


def signal(cheap=-1.0, turn=0.25, win=6, pxcut=0.5):
    s = (cz <= cheap) & (cz - cz.rolling(P(win), min_periods=1).min() >= turn)
    return s & ~(ps >= pxcut) if pxcut is not None else s


def run(sig, hold=6):
    held = sig.astype(float).rolling(P(hold), min_periods=1).max().fillna(0).astype(bool)
    r = {}
    for m in held.index:
        tk = [etf_of[s] for s in held.columns[held.loc[m]] if m in nxt.index and pd.notna(nxt.at[m, etf_of[s]])]
        if tk and m in nxt.index and pd.notna(bench.get(m)):
            r[m] = (nxt.loc[m, tk].mean(), bench[m], nxt.at[m, "SPY"], len(tk))
    return pd.DataFrame(r, index=["port", "bench", "spy", "k"]).T


def stats(p, lab):
    if p.empty:
        return dict(opt=lab, months=0)
    ex = p.port - p.bench
    eq = (1 + ex).cumprod()
    return dict(opt=lab, months=len(p), avg_k=p.k.mean(), ex_mo=100 * ex.mean(), ex_ann=100 * ex.mean() * PY,
                t=ex.mean() / ex.std() * np.sqrt(len(ex)), hit=100 * (ex > 0).mean(), ex_dd=100 * (eq / eq.cummax() - 1).min(),
                vs_spy_ann=100 * (p.port - p.spy).mean() * PY,
                h1=100 * PY * ex[ex.index < "2023-01-01"].mean(), h2=100 * PY * ex[ex.index >= "2023-01-01"].mean())


pd.set_option("display.width", 220)
print(f"months {cz.index.min().date()}..{cz.index.max().date()}  sectors with ETF {cz.shape[1]}  "
      f"(excess = next-month return minus equal-weight sector ETFs; h1 = 2019-22, h2 = 2023-26, annualized %)")
print("\n== ablation, deployed thresholds, hold 6m")
abl = {"cheap only": (cz <= -1),
       "turn only (any z)": (cz - cz.rolling(6, min_periods=1).min() >= 0.25),
       "cheap + turn (old bottom)": signal(pxcut=None),
       "cheap + turn - selloff (DEPLOYED)": signal(),
       "selloff bottoms only": signal(pxcut=None) & (ps >= 0.5)}
print(pd.DataFrame([stats(run(s), k) for k, s in abl.items()]).set_index("opt").round(2).to_string())

print("\n== hold period, deployed signal")
print(pd.DataFrame([stats(run(signal(), h), f"hold {h}m") for h in (1, 3, 6, 12)]).set_index("opt").round(2).to_string())

print("\n== threshold grid, hold 6m (cheap z, turn, window, px_sh cut)")
g = [stats(run(signal(ch, tu, w, pc)), f"z<={ch} turn{tu} win{w} px{pc}")
     for ch, tu, w, pc in itertools.product((-0.5, -1.0, -1.5), (0.1, 0.25, 0.5), (3, 6, 12), (0.5, None))]
g = pd.DataFrame(g).set_index("opt")
print(g.sort_values("ex_ann", ascending=False).round(2).to_string())
print(f"\ngrid: {len(g)} combos, {100 * (g.ex_ann > 0).mean():.0f}% positive excess, {100 * (g.t > 2).mean():.0f}% t>2, "
      f"both halves positive {100 * ((g.h1 > 0) & (g.h2 > 0)).mean():.0f}%; px cut helps in "
      f"{100 * (g[g.index.str.endswith('px0.5')].ex_ann.values > g[g.index.str.endswith('pxNone')].ex_ann.values).mean():.0f}% of pairs")
