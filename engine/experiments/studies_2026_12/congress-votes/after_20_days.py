#!/usr/bin/env python3
"""20 trading days after each floor vote. Usage: after_20_days.py events.csv prices.csv outdir
Buy at the close of day 0 (first close after the vote), sell 20 sessions later. Reuses big_study.py."""
import sys, io, contextlib
from pathlib import Path
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()): exec(open(Path(__file__).with_name("big_study.py")).read())
H = 20
D["raw20"] = [100*(px[t].values[p+H]/px[t].values[p]-1) if p+H < T else np.nan for t, p in zip(D.stock, D.p)]
D["abn20"] = [car(A[t, s], p, 1, H) for t, s, p in zip(D.stock, D.sector, D.p)]
D["with_vote20"] = D.abn20 * D.implied.replace(0, np.nan)
F = D[~D.kind.isin(["committee", "law"])].copy()
def line(n, S):
    S = S[S.with_vote20.notna()]; o, k, mu, sd, pv = placebo(S, 1, H); L = S.groupby("cl").with_vote20.mean()
    return dict(group=n, votes=S[["bill","vote"]].drop_duplicates().shape[0], bills=len(L), mean=round(o,2), median=round(S.with_vote20.median(),2), hit=round(100*(S.with_vote20>0).mean()),
                by_bill_mean=round(L.mean(),2), by_bill_median=round(L.median(),2), by_bill_hit=round(100*(L>0).mean()), t_bill=round(L.mean()/(L.std()/len(L)**.5),2), placebo_mean=round(mu,2), p=round(pv,3))
res = [line(n, D[m]) for n, m in G.items() if n not in ("committee approval", "signed into law")]
up, dn = F[F.implied == 1], F[F.implied == -1]; res += [line("implied up", up), line("implied down", dn)]
big = F[(F.z.abs() > 2) & (F.implied != 0)]; res += [line("vote day move >2 sd, as implied", big[np.sign(big.z) == big.implied]), line("vote day move >2 sd, against", big[np.sign(big.z) == -big.implied])]
f = F[(F.kind == "concur") & (F.ok == 1)]; res += [line("final agreement 2013-19", f[f.day < "2020"]), line("final agreement 2020-26", f[f.day >= "2020"]), line("final agreement ex 3 biggest bills", f[~f.bill.isin((f.with_vote20).groupby(f.bill).mean().nlargest(3).index)])]
pd.set_option("display.width", 260, "display.max_columns", 40, "display.max_rows", 200); print(pd.DataFrame(res).to_string(index=False))
sd = {}
for (t, s) in {(t, s) for t, s in zip(F.stock, F.sector)}:
    sd[t, s] = pd.Series(A[t, s]).rolling(H).sum().mul(100)
F["rank20"] = [ (sd[t, s].iloc[max(0, p-250):p].abs() > abs(v)).mean() if np.isfinite(v) else np.nan for t, s, p, v in zip(F.stock, F.sector, F.p, F.abn20)]
print("share of pairs whose 20-day move is in own top 5%:", round((F.rank20[F.abn20.notna()] < .05).mean(), 3))
g = F[F.with_vote20.notna()].groupby(["law", "day", "kind", "ok", "chamber"], dropna=False).agg(n=("stock", "size"), stocks=("stock", lambda v: " ".join(v)), day0=("raw_day", "mean"), raw20=("raw20", "mean"), with_vote20=("with_vote20", "mean"), same=("with_vote20", lambda v: (v > 0).mean())).reset_index()
print(g[g.n > 1].sort_values("with_vote20").round(1).iloc[np.r_[0:12, -18:0]].to_string(index=False))
k = F[F.law.str.contains("GENIUS|CLARITY|ROAD|First Step|Infrastructure law|2025 tax bill \\(clean|CHIPS|Russia sanctions|Data center power costs$|ADVANCE")]
print(k[["law", "day", "kind", "ok", "stock", "implied", "raw_day", "raw20", "abn20", "rank20"]].round(2).to_string(index=False))
F.drop(columns=["p"]).round({c: 3 for c in F.select_dtypes("number")}).to_csv(sys.argv[3] + "/after_20_days.csv", index=False)
