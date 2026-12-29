#!/usr/bin/env python3
"""Every bill with a floor vote (no hand picking): does the matching sector ETF move more than usual vs SPY on the vote's session?
Usage: all_bills_sector_test.py events.csv prices.csv"""
import sys, numpy as np, pandas as pd
M = {"Energy":"XLE","Health":"XLV","Finance and Financial Sector":"XLF","Science, Technology, Communications":"XLK","Transportation and Public Works":"IYT","Armed Forces and National Security":"ITA","Housing and Community Development":"XHB","Agriculture and Food":"MOO","Environmental Protection":"XLU","Commerce":"XLY","Foreign Trade and International Finance":"EEM","Taxation":"IWM"}
E = pd.read_csv(sys.argv[1], parse_dates=["ts"]); P = pd.read_csv(sys.argv[2], index_col=0, parse_dates=True); P = P[P.SPY.notna() & (P.index < "2026-12-28")]
R = P.pct_change(fill_method=None); idx = P.index; rng = np.random.default_rng(3)
E = E[E["area"].isin(M) & ~E.kind.isin(["committee","law"])]; E = E[(E.roll.notna())]
q = idx.searchsorted(E.ts.dt.normalize()); E["p"] = [p + (p < len(idx) and idx[p] == t.normalize() and t.hour >= 16) for p, t in zip(q, E.ts)]
print("roll-call votes", len(E), "bills", E.bill.nunique()); res = []
for a, etf in M.items():
    x = (R[etf] - R.SPY); z = (x / x.rolling(120).std().shift(1)).abs(); days = E[(E["area"] == a) & (E.p < len(idx))].p.unique(); lo = idx.searchsorted(pd.Timestamp("2013-01-01"))
    v = z.iloc[days].dropna(); base = z.iloc[[i for i in range(lo, len(idx)) if i not in set(days)]].dropna()
    bs = [rng.choice(base, len(v)).mean() for _ in range(3000)]; res.append((a, etf, len(v), v.mean(), base.mean(), (1 + sum(b >= v.mean() for b in bs)) / 3001))
print(pd.DataFrame(res, columns=["area","etf","vote_days","mean_abs_z","other_days","p_bigger"]).round(3).to_string(index=False))
