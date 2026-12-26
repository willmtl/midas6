#!/usr/bin/env python3
"""4% SWING ON THE CHEAP SECTOR (user: "focus the 4% ... in that cheap sector", 2026-12-26).
Playbook swing trades with a '+ 4% day' rule (swing_dump.py output, entry k0) split by the trade's GICS sector rank on the
sector-specific valuation score (sector_value_rotation.py -> sector_spec_z.csv) at the month-end before entry.
Cheap = the sector is among the K cheapest of 11. Tickers with no / several GICS sectors are dropped.
Run: deck-stack exec backend -- sh -c 'cd /app && python -I swing_cheap_sector.py _in/swing_trades.csv _in/sector_pe_bottom_members.json _in/sector_spec_z.csv'"""
import sys, json, pandas as pd

ETF = {"Communication Services": "XLC", "Consumer Discretionary": "XLY", "Consumer Staples": "XLP", "Energy": "XLE",
       "Financials": "XLF", "Healthcare": "XLV", "Industrials": "XLI", "Technology": "XLK", "Materials": "XLB",
       "Real Estate": "XLRE", "Utilities": "XLU"}
tr, mem, zf = sys.argv[1:4]
t = pd.read_csv(tr, parse_dates=["d_in"])
t = t[(t.entry == "k0") & t.rule.str.contains("4% day")]
sec = {}
for s, names in json.load(open(mem)).items():
    if s in ETF:
        for n in names: sec.setdefault(n, set()).add(ETF[s])
t["etf"] = t.t.map(lambda n: next(iter(sec[n])) if len(sec.get(n, ())) == 1 else None)
z = pd.read_csv(zf, index_col=0, parse_dates=True)
rk = z.rank(axis=1)                                        # 1 = cheapest
t["rank"] = [rk.at[m, e] if isinstance(e, str) and m in rk.index else float("nan")
             for m, e in zip(t.d_in.dt.to_period("M").dt.to_timestamp("M") - pd.offsets.MonthEnd(1), t.etf)]
print(f"4% day trades {len(t)}, with a sector + rank {t['rank'].notna().sum()}  ({t.d_in.min().date()}..{t.d_in.max().date()})")
t = t.dropna(subset=["rank"])


def row(g, lab):
    r = g.r * 100
    return dict(group=lab, n=len(r), mean=r.mean(), median=r.median(), hit=(r > 0).mean() * 100, big_win=(r >= 19.9).mean() * 100,
                bad=(r <= -15).mean() * 100, mean_no_top5=r.drop(r.nlargest(5).index).mean(),
                mean_17_23=r[g.d_in < "2024"].mean(), mean_24=r[g.d_in >= "2024"].mean())


rows = [row(t, "all")]
for k in (1, 2, 3):
    rows += [row(t[t["rank"] <= k], f"cheapest {k}"), row(t[t["rank"] > k], f"rest (not cheapest {k})")]
rows.append(row(t[t["rank"] >= 9], "dearest 3"))
pd.set_option("display.width", 200)
print(pd.DataFrame(rows).round(2).to_string(index=False))
print("\nby sector (any rank):", t.groupby("etf").r.agg(["size", "mean"]).round(3).T.to_string())
# ❌ 2026-12-26 no edge (engine/reports/cheap_sector_wheel.md): cheapest 3 mean 8.6% vs 6.9% rest, but 2024+ 2.6% vs 4.6%; cheapest 1 worse.
