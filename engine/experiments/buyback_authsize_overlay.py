"""Big buyback authorization day trade as an overlay on the live stack ("A+3D take 4x, wait", engine/.cache/stack_equity.csv,
copied from another worktree; built by swing_wheel/stack_equity_dump.py). Trade: session after the filing session, buy the open,
sell the close, short SPY against it (excess open-to-close from buyback_authsize_rows.csv), cost 10 bp round trip (20 bp shown).
Events: authorization >= 5% of market cap, market cap >= $1B. Overlay return on day d = w x mean of that day's trades, w = share
of stack equity per trading day (intraday only, no overnight capital). Sharpe = daily mean / std x sqrt(252), no risk-free.
  deck-stack exec backend -- python -m engine.experiments.buyback_authsize_overlay"""
import numpy as np, pandas as pd
import engine.data as D

eq = pd.read_csv(D.ROOT / "stack_equity.csv", index_col=0, parse_dates=True)["A+3D take 4x, wait"]
st = eq.pct_change().dropna()
E = pd.read_csv(D.ROOT.parent / "reports/buyback_authsize_rows.csv", parse_dates=["filed"])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=["oc"])
C = pd.read_parquet(D.ROOT / "backend/bb/grouped_close.parquet")
E["td"] = C.index[np.minimum(C.index.searchsorted(E.filed) + 1, len(C) - 1)]


def stats(r):
    e = (1 + r).cumprod()
    return f"CAGR {(e.iloc[-1] ** (252 / len(r)) - 1) * 100:5.1f}% Sharpe {r.mean() / r.std() * 252 ** .5:4.2f} DD {((e / e.cummax()).min() - 1) * 100:6.1f}%"


print(f"stack {st.index[0].date()}..{st.index[-1].date()}: {stats(st)}")
for cost in (.001, .002):
    day = (E.oc - cost).groupby(E.td).mean().reindex(st.index).fillna(0)
    print(f"\ncost {cost:.1%}: trade days {int((day != 0).sum())} of {len(day)}, corr with stack {day[day != 0].corr(st[day != 0]):+.2f}")
    for w in (.1, .25, .5, 1.0):
        r = st + w * day
        print(f"  w {w:4.2f}: {stats(r)} | 2020-23 {stats(r[:'2023'])} | 2024+ {stats(r['2024':])}")
    print(f"  stack alone 2020-23 {stats(st[:'2023'])} | 2024+ {stats(st['2024':])}")

# tails: w 0.25, 10 bp, without the best trade days (no-average rule)
day = (E.oc - .001).groupby(E.td).mean().reindex(st.index).fillna(0)
for k in (5, 10, 20, 37):
    d = day.copy(); d[d.nlargest(k).index] = 0
    print(f"w 0.25 without best {k:2d} trade days: {stats(st + .25 * d)}")
d = day.copy(); d[d.nsmallest(10).index] = 0
print(f"w 0.25 without worst 10 trade days: {stats(st + .25 * day)} (as is) vs {stats(st + .25 * d)}")
print("trade-day P&L quantiles:", day[day != 0].quantile([.05, .25, .5, .75, .95]).round(4).tolist())

# filter: only announcements with an earnings report within 3 days (earn label from buyback_authsize_earn.py)
I = pd.read_csv(D.ROOT.parent / "reports/buyback_authsize_intraday_rows.csv", parse_dates=["filed"])[["t", "filed", "earn"]].rename(columns={"t": "ticker"})
F = E.merge(I.drop_duplicates(["ticker", "filed"]), on=["ticker", "filed"], how="left")
for lab, m in (("with earnings", F.earn == "with earnings"), ("standalone", F.earn == "standalone")):
    day = (F[m].oc - .001).groupby(F[m].td).mean().reindex(st.index).fillna(0)
    print(f"\n{lab}: trade days {int((day != 0).sum())}")
    for w in (.25, .5):
        r = st + w * day
        print(f"  w {w}: {stats(r)} | 2020-23 {stats(r[:'2023'])} | 2024+ {stats(r['2024':])}")
    for k in (5, 10, 20):
        d = day.copy(); d[d.nlargest(k).index] = 0
        print(f"  w 0.25 without best {k:2d} trade days: {stats(st + .25 * d)}")

# filters: market-cap tier and authorization size (all from the same event set)
for lab, m in (("mcap $1-5B", F.mcap < 5e9), ("mcap > $5B", F.mcap >= 5e9), ("size >= 10%", F.sz >= .1), ("size 5-10%", F.sz < .1)):
    day = (F[m].oc - .001).groupby(F[m].td).mean().reindex(st.index).fillna(0)
    v = F[m & (F.filed > "2020-12-31")].oc - .001
    d = day.copy(); d[d.nlargest(10).index] = 0
    print(f"\n{lab}: n {m.sum()}, OOS med {v.median():+.2%} | w 0.25: {stats(st + .25 * day)} | without best 10: {stats(st + .25 * d)}")
