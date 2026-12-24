#!/usr/bin/env python3
"""BUYBACK PUT SALES (goal: "explore it until you find a way to trade it").
Idea: a company buying back its stock is a standing buyer on dips, so puts on it may be overpriced vs what it realises.
First trading Friday of each month, every chain_eod name with a buyback panel row (latest fd <= trade date): sell the put
nearest 5% OTM (strike nearest 0.95 x raw close), expiry 21-45 DTE nearest 30, at the 16:15 bid; hold to expiry, settle on the
raw close of the last session <= expiry. P&L as % of strike. Holds spanning a split skipped.
Groups: buyback cash / mcap quintile (pb, within the fd), share change (ns). IS 2020-2023, OOS 2024+.
Run: deck-stack exec backend -- python -u buyback_puts.py"""
import glob, os

import numpy as np, pandas as pd

from engine import data

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine/.cache/backend/bb")
p = pd.read_csv(os.path.join(D, "buyback_panel.csv"), parse_dates=["fd"])
p["pbq"] = p.groupby("fd").pb.transform(lambda v: pd.qcut(v.rank(method="first"), 5, labels=False) + 1 if v.notna().sum() >= 25 else v * np.nan)
p = p.sort_values("fd")
names = sorted(set(os.path.basename(x) for x in glob.glob(str(data.ROOT / "chain_eod" / "*"))) & set(p.t))
print("names with chains and a panel row:", len(names))

rows = []
for tk in names:
    fs = sorted(f for f in glob.glob(str(data.ROOT / "chain_eod" / tk / "*.parquet")) if os.path.basename(f)[:4].isdigit()
                and "_" not in os.path.basename(f))
    if not fs:
        continue
    try:
        b = data.bars(tk, "2020-01-01")
    except Exception as e:
        print(tk, "bars", e); continue
    c = pd.concat(pd.read_parquet(f, columns=["date", "expiration", "strike", "right", "bid"]) for f in fs)
    c = c[(c.right == "P") & (c.bid > 0)]
    c["date"], c["expiration"] = pd.to_datetime(c.date), pd.to_datetime(c.expiration)
    raw, ratio = b["close"], (b["close"] / b["adj_close"])
    fri = [g.index[0] for _, g in raw[raw.index.day_of_week == 4].groupby(raw[raw.index.day_of_week == 4].index.to_period("M"))]
    pp = p[p.t == tk]
    for d in fri:
        g = c[(c.date == d) & ((c.expiration - d).dt.days.between(21, 45))]
        if g.empty or d not in raw.index:
            continue
        g = g[g.expiration == min(g.expiration.unique(), key=lambda e: abs((e - d).days - 30))]
        S = raw[d]
        k = g.iloc[(g.strike - .95 * S).abs().argsort().iloc[0]]
        e = raw.loc[:k.expiration]
        if e.index[-1] <= d or e.index[-1] < k.expiration - pd.Timedelta(days=4):
            continue
        if abs(ratio[e.index[-1]] / ratio[d] - 1) > .01:   # split inside the hold
            continue
        row = pp[pp.fd <= d].tail(1)
        if row.empty:
            continue
        ST = e.iloc[-1]
        rows.append(dict(t=tk, d=d, K=k.strike, S=S, prem=k.bid / k.strike, pnl=(k.bid - max(k.strike - ST, 0)) / k.strike,
                         itm=ST < k.strike, pbq=row.pbq.iloc[0], ns=row.ns.iloc[0], mcap=row.mcap.iloc[0]))
r = pd.DataFrame(rows)
r.to_csv(os.path.join(D, "puts_rows.csv"), index=False)
print("trades:", len(r), r.d.min().date(), r.d.max().date())

G = {"pb top quintile": r.pbq == 5, "pb quintile 4": r.pbq == 4, "pb bottom 2 quintiles": r.pbq <= 2,
     "shrink < -2%": r.ns < -.02, "flat -2..+2%": r.ns.between(-.02, .02), "dilute > +2%": r.ns > .02, "all": r.pnl == r.pnl}
for per, m in (("IS 20-23", r.d < "2024"), ("OOS 24+", r.d >= "2024")):
    print(f"\n== {per} ==")
    for gn, gm in G.items():
        x = r[m & gm]
        bk = x.groupby("d").pnl.mean()   # monthly equal-weight book, 1x notional per month
        tr = x.pnl.drop(x.pnl.nlargest(max(1, len(x) // 20)).index)
        wk = x.pnl.drop(x.pnl.nsmallest(max(1, len(x) // 20)).index)
        print(f"  {gn:22s} n {len(x):5d} prem {x.prem.mean():.2%} pnl mean {x.pnl.mean():+.2%} med {x.pnl.median():+.2%} itm {x.itm.mean():.0%}"
              f" capture {x.pnl.sum() / x.prem.sum():+.0%} | book Sharpe {bk.mean() / bk.std() * 12 ** .5:.2f} worst month {bk.min():+.1%}"
              f" | no worst 5% {wk.mean():+.2%}")
    t_, b_ = r[m & (r.pbq == 5)].groupby("d").pnl.mean(), r[m & (r.pbq <= 2)].groupby("d").pnl.mean()
    dd = (t_ - b_).dropna()
    print(f"  top - bottom2 monthly: {dd.mean():+.2%} t {dd.mean() / dd.std() * len(dd) ** .5:+.1f} months {len(dd)}")
r["yr"] = r.d.dt.year
print("\nby year, mean pnl % strike:")
print(pd.DataFrame({gn: r[gm].groupby("yr").pnl.mean() * 100 for gn, gm in G.items()}).round(2).to_string())
