"""Big buyback authorization, day-after trade with options instead of stock (lead: buyback_authsize.md).
Events: buyback_authsize_rows.csv, authorization >= 5% of market cap, market cap >= $1B. Trade session = the session after the
filing session. Expiry: first Friday >= trade day + 4 days that ThetaData has (up to 4 Fridays tried). Strike: at the money =
strike with the smallest |call mid - put mid| at 09:35. Buy the call at the 09:35 ask, sell at the 15:50 bid (also mid to mid).
P&L in % of premium and in % of the stock price (comparable with the stock trade's open-to-close, which is vs SPY: here raw).
  deck-stack exec backend -- timeout 3000 python -u -m engine.experiments.buyback_authsize_options"""
import numpy as np, pandas as pd
import engine.data as D

E = pd.read_csv(D.ROOT.parent / "reports/buyback_authsize_rows.csv", parse_dates=["filed"])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].copy()
C = pd.read_parquet(D.ROOT / "backend/bb/grouped_close.parquet")
pos = C.index.searchsorted(E.filed) + 1
E = E[pos < len(C)].assign(td=C.index[pos[pos < len(C)]])
E = E[E.td >= "2016-06-01"]
print("events", len(E), flush=True)
rows = []
for x in E.itertuples():
    fri = [x.td + pd.Timedelta(days=4 + (4 - (x.td + pd.Timedelta(days=4)).dayofweek) % 7 + 7 * k) for k in range(4)]
    df = None
    for ex in fri:
        try: df = D.chain_5m(x.ticker, x.td.date(), ex.date())
        except Exception as e: print(x.ticker, x.td.date(), ex.date(), "err", str(e)[:80], flush=True); df = None
        if df is not None and len(df): break
    if df is None or not len(df):
        continue
    t = df.timestamp.dt.strftime("%H:%M")
    a, b = df[(t == "09:35") & (df.bid > 0)], df[(t == "15:50") & (df.bid > 0)]
    if a.empty or b.empty:
        continue
    a = a.assign(mid=(a.bid + a.ask) / 2)
    w = a.pivot_table(index="strike", columns="right", values="mid").dropna()
    if w.empty or "C" not in w:
        continue
    k = (w.C - w.P).abs().idxmin()
    S = k + w.C[k] - w.P[k]   # parity spot estimate at 09:35
    ca, cb = a[(a.strike == k) & (a.right == "C")].iloc[0], b[(b.strike == k) & (b.right == "C")]
    if cb.empty:
        continue
    cb = cb.iloc[0]
    rows.append(dict(t=x.ticker, filed=x.filed, td=x.td, exp=ex, S=S, K=k, ask0=ca.ask, mid0=ca.mid, bid1=cb.bid,
                     mid1=(cb.bid + cb.ask) / 2, oc=x.oc, sz=x.sz, mcap=x.mcap))
R = pd.DataFrame(rows)
R.to_csv(D.ROOT.parent / "reports/buyback_authsize_options_rows.csv", index=False)
R["prem_ask_bid"] = R.bid1 / R.ask0 - 1
R["prem_mid"] = R.mid1 / R.mid0 - 1
R["stk_ask_bid"] = (R.bid1 - R.ask0) / R.S
R["spread"] = 2 * (R.ask0 - R.mid0) / R.mid0
print("trades", len(R))
for per, m in (("IS <=2020", R.filed <= "2020-12-31"), ("OOS 2021+", R.filed > "2020-12-31")):
    print(f"\n== {per} ==")
    for c in ("prem_ask_bid", "prem_mid", "stk_ask_bid", "spread", "oc"):
        s = R.loc[m, c].dropna(); k = s.drop(s.nlargest(len(s) // 20).index)
        print(f"  {c:13s} n {len(s):4d} mean {s.mean():+.2%} med {s.median():+.2%} hit {(s > 0).mean():.0%} | no top5% {k.mean():+.2%}")
