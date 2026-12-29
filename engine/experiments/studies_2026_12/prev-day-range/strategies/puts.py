"""Usage: puts.py YAHOO_DIR FIVE_MIN_DIR QQQ_CHAIN_DIR   (cash-secured QQQ puts on real end-of-day bid/ask)"""
import sys, duckdb, numpy as np, pandas as pd
from strat import load, rf, report
q = load("QQQ")["2010-12-01":"2025-12-15"]; FEE = .0065
c, H, L = q.close, q.high.shift(1), q.low.shift(1)
state = pd.Series(np.where(c < L, "below", np.where(c > H, "above", "inside")), q.index).shift(1)   # yesterday's close vs the range before it
con = duckdb.connect(); con.register("px", q.reset_index(names="d")[["d", "close"]])
o = con.sql(f"""select c.date::date d, c.expiration::date e, c.strike k, c.bid, c.ask, abs(c.delta) dl from '{sys.argv[3]}/options_*.parquet' c
  join px on c.date::date=px.d::date where c.type='put' and c.ask>0 and c.strike between px.close*.7 and px.close*1.02 and c.expiration::date-c.date::date between 0 and 45""").df()
o["d"], o["e"] = pd.to_datetime(o.d), pd.to_datetime(o.e); o = o.drop_duplicates(["d", "e", "k"]); o["dte"] = (o.e - o.d).dt.days
mark = {k: g.set_index("d")[["bid", "ask"]].mean(axis=1) for k, g in o.groupby(["e", "k"])}
byday = {d: g for d, g in o[(o.dte >= 4) & (o.bid > 0) & ((o.ask - o.bid) <= (.1 + .25 * o.ask))].groupby("d")}
days = q["2011-03-23":].index; f = rf(q.index)
def sim(dte, rule, when):
    r = pd.Series(f.reindex(days).values, days); pos = pd.Series(0., days); tr = []; i = 0
    while i < len(days) - 1:
        d = days[i]; g = byday.get(d); lo, hi = (4, 11) if dte == 7 else (21, 45)
        if g is None or (when != "always" and state[d] != when): i += 1; continue
        g = g[(g.dte >= lo) & (g.dte <= hi)]
        if g.empty: i += 1; continue
        g = g[(g.dte - dte).abs() == (g.dte - dte).abs().min()]; g = g[g.e == g.e.min()]
        if rule == "prior low":
            g = g[g.k <= min(q.low.shift(1)[d], c[d])]
            if g.empty: i += 1; continue
            p = g.loc[g.k.idxmax()]
        else:
            g = g[(g.dl > rule * .6) & (g.dl < rule * 1.4)]
            if g.empty: i += 1; continue
            p = g.loc[(g.dl - rule).abs().idxmin()]
        j = days.searchsorted(p.e, side="right") - 1
        if p.e > days[-1]: break
        m = mark[(p.e, p.k)].reindex(days[i:j + 1]).ffill(); pay = max(p.k - c[days[j]], 0); m.iloc[-1] = pay * 1 + (.0002 * p.k if pay else 0)
        eq = 1 + (p.bid - FEE - m) / p.k                       # equity per $ of collateral, marked at mid
        r.iloc[i] = (1 + r.iloc[i]) * eq.iloc[0] - 1
        x = eq / eq.shift(1) - 1; r.iloc[i + 1:j + 1] += x.iloc[1:].values; pos.iloc[i + 1:j + 1] = 1
        tr.append((p.bid - FEE - m.iloc[-1]) / p.k); i = j
    return r, pos, tr
res, n = {}, {}
for dte in (7, 30):
    for rule in (.16, .30, "prior low"):
        for when in ("always", "below", "above", "inside"):
            r, p, t = sim(dte, rule, when); k = ("puts", f"{dte}d {rule} {when}"); res[k] = (r, p); n[k] = (len(t), round(100 * np.mean(np.array(t) > 0)), round(100 * np.mean(t), 3), round(100 * min(t), 1))
print("trades, win%, mean % of collateral, worst %"); print(pd.DataFrame(n, index=["n", "win", "mean", "worst"]).T.to_string())
report("QQQ PUTS", res, q.adj.pct_change().reindex(days), ("2011-03-24", "2018-12-31"), ("2019-01-01", "2025-12-15"))
