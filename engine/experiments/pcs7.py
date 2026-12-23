"""7-DTE put credit spreads with VIX buckets and a low-cushion skip (videos UG17h1fe3NU / rlHoqOXOHRY, Option Income
Academy "How I Sell SPX Options Every Week"): every Friday sell a ~5-20 delta put expiring next Friday, buy one ~2% of
spot below; variants trade every week, only above the 200-day SMA, only in a VIX bucket, or skip weeks whose short
strike is closer than the median cushion of its VIX bucket (expanding median of earlier weeks, no look-ahead).
SPY stands in for SPX (same index, 15:50 chains cached). Fill at the touch (short bid, long ask) and at mid; held to
expiry and settled at intrinsic on SPY's close (shortcut: no 50% profit take, which needs intraday marks).
Return per trade = P&L / max loss; a week without a trade returns 0. Account: max loss = U of capital each week.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/pcs7.py"""
import numpy as np
import pandas as pd
from engine.vol import _ncdf
from engine import data

U, WID = 0.25, 0.02
b = data.bars("SPY", "2019-01-01")
S = b["close"] if "close" in b else b["adj_close"]
sma = b["adj_close"].rolling(200).mean() < b["adj_close"]
vix = data.fred("VIXCLS").reindex(S.index, method="ffill")
ch = pd.concat([data.chain_at("SPY", y) for y in range(2020, 2027)], ignore_index=True)
ch = ch[ch.right == "P"]
ch = {d: g for d, g in ch.groupby("date")}


def put_delta(s, k, t, mid):
    """Black-Scholes put delta (r = 0) from the IV that prices mid, by bisection, vectorized."""
    lo, hi = np.full(len(k), 1e-3), np.full(len(k), 5.0)
    for _ in range(50):
        v = (lo + hi) / 2
        d1 = (np.log(s / k) + v * v * t / 2) / (v * np.sqrt(t))
        p = k * _ncdf(-d1 + v * np.sqrt(t)) - s * _ncdf(-d1)
        lo, hi = np.where(p < mid, v, lo), np.where(p < mid, hi, v)
    return -_ncdf(-d1)


fridays = [d for d in S.index if d.weekday() == 4 and d in ch and d >= pd.Timestamp("2020-01-01")]
rows = []
for d in fridays:
    g, s = ch[d], S[d]
    g = g[(g.expiration - d).dt.days.between(6, 8)]
    if g.empty:
        continue
    e = g.expiration.max()   # next Friday: SPY lists daily expiries, min() would pick Thursday
    g = g[(g.expiration == e) & (g.strike < s) & (g.ask > 0)].sort_values("strike")
    if len(g) < 5 or e not in S.index:
        continue
    mid = ((g.bid + g.ask) / 2).values
    dl = -put_delta(s, g.strike.values, (e - d).days / 365, mid)
    for tgt in (0.05, 0.10, 0.20):
        i = np.abs(dl - tgt).argmin()
        sh = g.iloc[i]
        lg = g[g.strike <= sh.strike - WID * s]
        if lg.empty:
            continue
        lg = lg.iloc[-1]
        w = sh.strike - lg.strike
        pay = max(sh.strike - S[e], 0) - max(lg.strike - S[e], 0)
        for fill, cr in (("touch", sh.bid - lg.ask), ("mid", (sh.bid + sh.ask - lg.bid - lg.ask) / 2)):
            if cr <= 0:
                continue
            rows.append(dict(date=d, tgt=tgt, fill=fill, ror=(cr - pay) / (w - cr), credit=cr / w,
                             cushion=1 - sh.strike / s, vix=vix[d], up=bool(sma[d])))
t = pd.DataFrame(rows)
t["bucket"] = pd.cut(t.vix, [0, 15, 20, 40, 999], labels=["<15", "15-20", "20-40", "40+"], right=False)
# low cushion: closer than the median cushion of earlier weeks in the same VIX bucket (same delta, same fill)
t["med"] = t.groupby(["tgt", "fill", "bucket"], observed=True).cushion.transform(lambda c: c.expanding().median().shift())
weeks = pd.Index(fridays)
PER = (("all", "2020", "2026"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))   # string slices include the end year


def line(r):
    """Weekly returns (0 when skipped) at utilization U: trades, win, Sharpe, CAGR, max DD, worst trade, top-5 share."""
    acct = (U * r).reindex(weeks, fill_value=0)
    out = []
    for name, a, z in PER:
        x, tr = acct[a:z], r[a:z]
        if len(tr) == 0:
            continue
        eq = (1 + x).cumprod()
        yrs = len(x) / 52
        top = tr.sort_values().iloc[-5:].sum() / tr.sum() if tr.sum() > 0 else np.nan
        out.append(f"{name} n{len(tr):4d} win {(tr > 0).mean():4.0%} Sh {x.mean() / x.std() * np.sqrt(52):+.2f} "
                   f"CAGR {(eq.iloc[-1] ** (1 / yrs) - 1) * 100:+6.1f} DD {(eq / eq.cummax() - 1).min() * 100:6.1f} "
                   f"worst {tr.min():+.2f} top5 {top:5.0%}")
    return "\n    ".join(out)


out = [__doc__.splitlines()[0], f"utilization U={U}, width {WID:.0%} of spot; ror = P&L / max loss per trade", ""]
spy = S.pct_change().resample("W-FRI").apply(lambda x: (1 + x).prod() - 1).reindex(weeks).fillna(0)
for name, a, z in PER:
    x = spy[a:z]
    out.append(f"SPY buy & hold {name}: Sh {x.mean() / x.std() * np.sqrt(52):+.2f}")
for (tgt, fill), g in t.groupby(["tgt", "fill"]):
    g = g.set_index("date")
    out.append(f"\n{tgt:.2f} delta, fill {fill}, mean credit {g.credit.mean():.1%} of width, mean cushion {g.cushion.mean():.1%}")
    variants = {"every week": g, "SPY > SMA200": g[g.up], "VIX < 40": g[g.bucket != "40+"],
                "cushion >= bucket median": g[g.cushion >= g.med], "SMA200 + cushion": g[g.up & (g.cushion >= g.med)]}
    variants.update({f"VIX {k} only": g[g.bucket == k] for k in ("<15", "15-20", "20-40")})
    for k, v in variants.items():
        out.append(f"  {k}\n    {line(v.ror)}")
    yr = g.ror.groupby(g.index.year).sum()
    out.append("  sum of ror by year: " + " ".join(f"{y} {v:+.2f}" for y, v in yr.items()))
open("engine/reports/pcs7.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out[:8]))
t.to_csv("engine/.cache/pcs7_trades.csv", index=False)
