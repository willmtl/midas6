"""Sharpe-3 round 27: SPY 0DTE iron condor from sharpe3_0dte_fetch.py (_0dte/, quotes at 10:00). Spot at 10:00 from put-call parity at the strike
where call and put mids are closest. Short strikes w OTM, long wings w + 1% OTM; sell at the bid, buy at the ask, $0.65 per contract per leg;
held to the close and settled at intrinsic on the SPY 16:00 price (close of the 15:59 1m bar, _intraday/SPY.parquet). Daily return = P&L / max loss (wing width - credit).
Writes _eq_0dte.csv for sharpe3.py."""
import os, glob, pandas as pd

b = pd.read_parquet("engine/.cache/backend/intraday/SPY.parquet").reset_index()  # EODHD 1m, unadjusted (core_candle is dividend-adjusted)
b = b[b.t.dt.strftime("%H:%M") == "15:59"]
cl = b.set_index(b.t.dt.normalize()).close

def condor(q, S, X, w):
    c, p = q[q.right == "CALL"].set_index("strike"), q[q.right == "PUT"].set_index("strike")
    sc, lc = c.index[c.index >= S * (1 + w)].min(), c.index[c.index >= S * (1 + w + .01)].min()
    sp, lp = p.index[p.index <= S * (1 - w)].max(), p.index[p.index <= S * (1 - w - .01)].max()
    if pd.isna([sc, lc, sp, lp]).any() or c.ask[lc] <= 0 or p.ask[lp] <= 0:
        return None
    credit = c.bid[sc] - c.ask[lc] + p.bid[sp] - p.ask[lp] - 4 * .0065
    loss = min(max(X - sc, 0), lc - sc) + min(max(sp - X, 0), sp - lp)
    return (credit - loss) / (max(lc - sc, sp - lp) - credit)

out = {}
for f in sorted(glob.glob("engine/.cache/backend/0dte/*.parquet")):
    d = pd.Timestamp(os.path.basename(f)[:8])
    if os.path.getsize(f) == 0 or d not in cl.index:
        continue
    q = pd.read_parquet(f)
    q = q[(q.bid > 0) | (q.ask > 0)]
    m = q.pivot_table(index="strike", columns="right", values=["bid", "ask"]).dropna()
    if m.empty:
        continue
    mid = (m.bid + m.ask) / 2
    k = (mid.CALL - mid.PUT).abs().idxmin()
    S = k + mid.CALL[k] - mid.PUT[k]
    out[d] = {f"condor {w:.1%}": condor(q, S, cl[d], w) for w in (.005, .0075, .01)}
out = pd.DataFrame(out).T.astype(float).fillna(0)
out.to_csv("_eq_0dte.csv")
sr = lambda x: x.mean() / x.std() * 252 ** .5
for k in out:
    x = out[k]
    print(f"{k:14} n {len(x)} S all {sr(x):5.2f} IS<2024 {sr(x[:'2023']):5.2f} OOS 2024+ {sr(x['2024':]):5.2f} win {(x > 0).mean():.2f} mean {x.mean():+.4f} "
          f"p1 {x.quantile(.01):+.3f} worst {x.min():+.3f} no-10-best S {sr(x.drop(x.nlargest(10).index)):5.2f} by year {dict((y, round(sr(v), 2)) for y, v in x.groupby(x.index.year))}")
