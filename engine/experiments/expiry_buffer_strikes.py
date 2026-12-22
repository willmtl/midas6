"""Expiry-buffer strike-miss count (expiry_buffer.py follow-up): the live wheel's 7-day ~0.20-delta QQQ put, picked from the cached
16:15 EOD chain 5 sessions before each expiry (EOD is fine for strike choice only; delta = Black-Scholes at the mid's IV). On expiry
day, 15:45 spot = open of the 15:45 5-min bar, close = close of the 15:55 bar. Miss = spot > K*(1+b) at 15:45 (bot leaves it OTM)
but close < K (assigned). Also near-strike days (spot within b of K): how often a buffer rule would act. 2020-03+, IS/OOS split.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python engine/experiments/expiry_buffer_strikes.py"""
import pandas as pd
from engine import data
from engine.data import ROOT
from engine.vol import implied_vol, bs_delta, year_frac

C = pd.concat([pd.read_parquet(f) for f in sorted((ROOT / "chain_eod" / "QQQ").glob("*.parquet"))])
C = C[C.right.astype(str).str.upper().str[0] == "P"]
C["date"], C["expiration"] = pd.to_datetime(C.date), pd.to_datetime(C.expiration)
px = data.bars("QQQ", "2020-03-01").close
days = px.index
rows = []
for x in sorted(C.expiration.unique()):
    if x not in days or x < pd.Timestamp("2020-03-09"):
        continue
    i = days.get_loc(x)
    d = days[i - 5]
    g = C[(C.date == d) & (C.expiration == x) & (C.bid > 0)]
    if g.empty:
        continue
    S, T = px[d], year_frac(d, x)
    iv = pd.Series(implied_vol(((g.bid + g.ask) / 2).values, S, g.strike.values, T, "P")).fillna(0.2).values
    K = g.strike.iloc[abs(abs(bs_delta(S, g.strike.values, T, iv, "P")) - 0.20).argmin()]
    b5 = data.bars_5m("QQQ", x.date())
    t = b5.index.strftime("%H:%M")
    if "15:45" in t and "15:55" in t:
        rows.append((x, K, b5.open[t == "15:45"].iloc[0], b5.close[t == "15:55"].iloc[0]))
r = pd.DataFrame(rows, columns=["x", "K", "s", "c"]).set_index("x")
out = [__doc__, f"expiries {len(r)} ({r.index[0]:%Y-%m-%d}..{r.index[-1]:%Y-%m-%d}); assigned (close < K) {(r.c < r.K).sum()}",
       "| period | buffer b | expiries | near (K <= spot <= K(1+b)) | misses (spot > K(1+b), close < K) | assigned total |", "|---" * 6 + "|"]
for lab, y in (("all", r), ("IS 2020-23", r[:"2023"]), ("OOS 2024+", r["2024":])):
    for b in (0, 0.001, 0.003, 0.005):
        near = ((y.s >= y.K) & (y.s <= y.K * (1 + b))).sum()
        miss = ((y.s > y.K * (1 + b)) & (y.c < y.K)).sum()
        out.append(f"| {lab} | {100 * b:.1f}% | {len(y)} | {near} | {miss} | {(y.c < y.K).sum()} |")
m = r[(r.s > r.K) & (r.c < r.K)]
out.append("misses at b=0 (15:45 spot above K, closed below): " + "; ".join(f"{i:%Y-%m-%d} K {k} spot {s:.2f} close {c:.2f}" for i, (k, s, c) in m[["K", "s", "c"]].iterrows()))
print("\n".join(out))
open("engine/reports/expiry_buffer.md", "a").write("\n## Strike-miss count (expiry_buffer_strikes.py)\n```\n" + "\n".join(out) + "\n```\n")
