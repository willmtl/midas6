#!/usr/bin/env python3
"""One row per law x vote x STOCK (no averaging). Usage: law_stock_pairs.py prices.csv outdir
raw = plain return %, abn = return % after removing SPY and sector-ETF beta. t = abn vs that stock's own prior 120d daily noise.
rank = share of the stock's prior 250 sessions with a bigger absolute abnormal move (small = unusual day)."""
import sys, io, contextlib
import numpy as np, pandas as pd
from pathlib import Path
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(Path(__file__).with_name("vote_event_study.py")).read())
A = {(b, t): abnormal(t, s) for b, (tk, s) in B.items() for t in tk if t in R}
out = []
for (law, b, sg, ch, ts, ok, *_), p in zip(E, D.pos):
    for t in B[b][0]:
        if t not in R or not np.isfinite(A[b, t].iloc[p]): continue
        a = A[b, t]; h = a.iloc[max(0, p-250):p].dropna(); s = a.iloc[p-LAG-W:p-LAG].std()
        P = px[t]; f = lambda i, j: 100*(P.iloc[j]/P.iloc[i]-1) if i >= 0 and j < len(P) else np.nan
        out.append(dict(law=law, vote=ts, chamber=ch, result="advanced" if ok else "FAILED", implied="up" if sg*(1 if ok else -1) > 0 else "down",
            stock=t, day=str(idx[p].date()), raw_day=f(p-1, p), abn_day=100*a.iloc[p], t=a.iloc[p]/s, rank=(h.abs() > abs(a.iloc[p])).mean(),
            raw_10d_before=f(p-11, p-1), raw_5d_after=f(p, p+5), raw_21d_after=f(p, p+21),
            abn_5d_after=100*car(a.values, p, (1, 5)), abn_21d_after=100*car(a.values, p, (1, 21))))
T = pd.DataFrame(out).round(2); T.to_csv(sys.argv[2] + "/law_stock_pairs.csv", index=False)
if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 400)
    print(len(T), "pairs;", (T.t.abs() > 2).sum(), "with |t|>2;", (T["rank"] < .05).sum(), "in the stock's top 5% of days")
    print(T[(T["rank"] < .05)].to_string())
    g = T.groupby(["law", "stock"]); q = g.agg(votes=("t", "size"), sum_abn=("abn_day", "sum"), same=("abn_day", lambda v: abs(np.sign(v).sum()) == len(v)), z=("t", lambda v: v.sum()/len(v)**.5), implied=("implied", "first"))
    print(q[(q.votes > 1) & (q.z.abs() > 1.6)].round(2).to_string())
