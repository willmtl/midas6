"""Does the record of the last four earnings reports (beats out of 4, known before entry) improve the live 4% rule?
Rule = backend/swing_scanner.scan() on `main`, 4%-day signals, pullback10 entry, +20% / 21 sessions / no stop (swing_dump.py).
Sleeve = 5 slots, cash otherwise, 0.2% per round trip. Variants fixed before running. IS <= 2023, OOS 2024+.
Data: Yahoo daily bars (px.parquet: t,d,Open,High,Low,Close,Volume), earnings from github.com/vivek-v-rao/Earnings-Dates.
Universe is rebuilt from stocks still listed in Jan 2026 (no DB here), so levels are biased up; compare variants, not levels.
Usage: python beat_record_4pct_rule.py <midas6 main checkout> <earnings_dates_all.csv> <px.parquet>"""
import sys, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.join(sys.argv[1], "backend"))
from swing_scanner import scan
from swing_portfolio import sim
from exits import bracket, days
rng = np.random.default_rng(0)
e = pd.read_csv(sys.argv[2]); e.columns = ["ed", "utc", "date", "t", "est", "act", "s", "ds"]
e["date"] = pd.to_datetime(e.date); e["amc"] = pd.to_datetime(e.ed.str[:19]).dt.hour >= 12
e["s"] = e.s.where(e.s.notna(), e.act - e.est)
e = e.dropna(subset=["s"]).sort_values(["t", "date"])
e = e[~(e.groupby("t").date.diff().dt.days < 45)]
e["b"] = (e.s > 0) * 1.; e["l4"] = e.groupby("t").b.transform(lambda z: z.rolling(4).sum())
EV = {t: g for t, g in e.groupby("t")}
px = pd.read_parquet(sys.argv[3]); px["d"] = pd.to_datetime(px.d)
B = {t: g.set_index("d").sort_index() for t, g in px.groupby("t")}
spy = B.pop("SPY").Close
END = pd.Timestamp("2026-01-31")   # earnings history ends here
px["dv"] = px.Close * px.Volume; px["y"] = px.d.dt.year
dv = px[~px.t.isin(["SPY", "QQQ"])].groupby(["t", "y"]).dv.agg(["mean", "size"]).query("size>150")["mean"].reset_index()
TOP = {n: {y + 1: set(g.nlargest(n, "mean").t) for y, g in dv.groupby("y")} for n in (100, 500)}

def record(t, day):   # beats in the last 4 reports known before `day`'s open (after-close report of the day before counts)
    g = EV.get(t)
    if g is None: return np.nan
    p = g[g.date < day]
    return p.l4.iloc[-1] if len(p) >= 4 and (day - p.date.iloc[-1]).days <= 125 else np.nan

rows = []
for t, b in B.items():
    o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
    if len(b) < 300 or t == "QQQ": continue
    for d, _, k, *_ in scan(t, b.Close, len(b)):
        s = b.index.get_loc(pd.Timestamp(d))
        if "4% day" not in k or s < 252 or d.year < 2008 or t not in TOP[500].get(d.year, ()): continue
        i = next((j for j in range(s + 1, s + 11) if j + 22 <= len(c) and c[j] <= .97 * c[s]), None)
        if i is None or b.index[i + 1] > END: continue
        n = days(o, h, l, i, 21, .2, -9); idx = b.index[i + 1:i + n + 1]; path = pd.Series(c[i + 1:i + n + 1] / o[i + 1], idx)
        r = bracket(o, h, l, c, i, 21, .2, -9); L = record(t, idx[0])
        cut = None                      # last close before a report that falls inside the trade
        g = EV.get(t)
        if g is not None:
            for x in g[(g.date >= idx[0]) & (g.date <= idx[-1])].itertuples():
                q = idx[idx <= x.date] if x.amc else idx[idx < x.date]
                if len(q) and q[-1] < idx[-1]: cut = (q[-1], path[q[-1]] - 1); break
        rows.append(dict(t=t, a=idx[0], z=idx[-1], k=("30 +" in k) * -1, r=r, path=path, L=L, cut=cut, top100=t in TOP[100].get(d.year, ()), after=(1 + r) / (1 + cut[1]) - 1 if cut else np.nan))
T = pd.DataFrame(rows).dropna(subset=["L"]).reset_index(drop=True)

def book(g, rank=None, size=None, cutrule=None, w0="2008"):
    q = []
    for i, x in g.iterrows():
        z, r, p = x.z, x.r, x.path
        if cutrule is not None and x.cut is not None and cutrule(x.L): z, r = x.cut; p = p[:z]
        q.append((x.a, z, rank(x) if rank else x.k, x.t, r, p))
    s = spy[w0:END]; w = {(x.t, x.a): size(x) for _, x in g.iterrows()} if size else None
    return sim(q, 5, .002, s, False, True, w=w)[3]
def st(q, a, b):
    q = q[a:b]; r = q.pct_change().dropna(); y = len(r) / 252
    return f"{100*((q.iloc[-1]/q.iloc[0])**(1/y)-1):5.1f} / {r.mean()/r.std()*252**.5:4.2f} / {100*(q/q.cummax()-1).min():5.1f}"
V = {"live rule": lambda g: book(g), "only 4 of 4 beats": lambda g: book(g[g.L == 4]), "only 3+ of 4": lambda g: book(g[g.L >= 3]),
     "only under 4 of 4 (placebo)": lambda g: book(g[g.L < 4]), "4 of 4 picked first": lambda g: book(g, rank=lambda x: -x.L),
     "4 of 4 at 1.5x size": lambda g: book(g, size=lambda x: 1.5 if x.L == 4 else 1.),
     "sell before report if under 3 of 4": lambda g: book(g, cutrule=lambda L: L < 3), "sell before report if under 4 of 4": lambda g: book(g, cutrule=lambda L: L < 4),
     "sell before every report": lambda g: book(g, cutrule=lambda L: True)}
def boot(z, m, col="r"):
    k = z.a.dt.to_period("M").astype(str).values; u = np.unique(k); ix = {x: np.flatnonzero(k == x) for x in u}; v, m = z[col].values, m.values; o = []
    for _ in range(2000):
        j = np.concatenate([ix[x] for x in rng.choice(u, len(u))]); o.append(v[j][m[j]].mean() - v[j][~m[j]].mean())
    return np.nanpercentile(np.array(o) * 100, [2.5, 97.5]).round(1)
for lab, g in (("TOP 100 by prior-year dollar volume (live universe, rebuilt)", T[T.top100]), ("TOP 500 (more trades)", T)):
    print(f"\n=== {lab}: {len(g)} trades, {g.t.nunique()} names")
    print((g.groupby("L").r.agg(n="size", mean="mean", median="median", win=lambda z: (z > 0).mean()) * [1, 100, 100, 100]).round(1).to_string())
    for p, z in (("2008-23", g[g.a < "2024"]), ("2024+", g[g.a >= "2024"])):
        m = z.L == 4; print(f"{p}: 4/4 {100*z.r[m].mean():.2f}% (n {m.sum()}) vs rest {100*z.r[~m].mean():.2f}% (n {(~m).sum()}), 95% CI of gap {boot(z, m)}")
    x = g.dropna(subset=["after"]); m = x.L == 4
    print(f"report inside trade, return from the close before it to the exit: 4/4 {100*x.after[m].mean():.2f}% (n {m.sum()}), rest {100*x.after[~m].mean():.2f}% (n {(~m).sum()}), under 3 {100*x.after[x.L<3].mean():.2f}% (n {(x.L<3).sum()}); gap CI {boot(x, m, 'after')}")
    print(f"{'5-slot sleeve: CAGR / Sharpe / max DD':<38}{'2008-2023':<24}2024-Jan 2026")
    for n, f in V.items():
        q = f(g); print(f"{n:<38}{st(q,'2008','2023'):<24}{st(q,'2024','2026')}")
# The rule's own saved trades (point-in-time top 100, delisted names included): engine/reports/swing_borrow_split_rows.csv, pullback10
R = pd.read_csv(os.path.join(sys.argv[1], "engine/reports/swing_borrow_split_rows.csv"), parse_dates=["d_in", "d_out"])
R = R[(R.entry == "pullback10") & (R.d_in <= END)]; n0 = len(R); R["L"] = [record(t.replace(".", "-"), d) for t, d in zip(R.t, R.d_in)]
R["t"] = R.t.str.replace(".", "-", regex=False); live = T[T.top100].merge(R[["t", "d_in", "r"]], left_on=["t", "a"], right_on=["t", "d_in"], suffixes=("", "_log"))
print(f"\n=== SAVED TRADES of the 4% rule 2017+: {n0}, with earnings record {R.L.notna().sum()}; {len(live)} also in the rebuild, return corr {live.r.corr(live.r_log):.3f}")
R = R.dropna(subset=["L"]); R = R[R.t.isin(B)].reset_index(drop=True); R["a"], R["z"], R["k"], R["cut"] = R.d_in, R.d_out, R.rule.str.contains("30 +", regex=False) * -1, None
R["path"] = [B[t].Close[a:z] / B[t].Open.asof(a) for t, a, z in zip(R.t, R.a, R.z)]
print((R.groupby("L").r.agg(n="size", mean="mean", median="median", win=lambda z: (z > 0).mean()) * [1, 100, 100, 100]).round(1).to_string())
m = R.L == 4; print(f"4/4 {100*R.r[m].mean():.2f}% (n {m.sum()}) vs rest {100*R.r[~m].mean():.2f}% (n {(~m).sum()}), CI of gap {boot(R, m)}")
for n in list(V)[:6]:
    f = {"live rule": {}, "4 of 4 picked first": dict(rank=lambda x: -x.L), "4 of 4 at 1.5x size": dict(size=lambda x: 1.5 if x.L == 4 else 1.)}.get(n, {})
    g = R[R.L == 4] if n == "only 4 of 4 beats" else R[R.L >= 3] if n.startswith("only 3+") else R[R.L < 4] if "placebo" in n else R
    q = book(g, w0="2017", **f); print(f"{n:<38}{st(q,'2017','2023'):<24}{st(q,'2024','2026')}")
# QQQ wheel: option P&L needs the ThetaData chains (not here). Proxy: on days the live rule skips the put (a mega cap reports within
# 10 calendar days), QQQ's next-5-session return and how often it falls 3%+, by whether every reporter in the window has a 4/4 record.
M = e[e.t.isin(["AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL"])].copy(); M["prev"] = M.groupby("t").l4.shift(); M = M[(M.date >= "2020-03") & (M.date <= END)]
print("\nMega-cap reports 2020-03+ by beats in the previous 4:", M.groupby("prev").b.agg(["size", "mean"]).round(2).to_dict("index"))
Q = B["QQQ"].Close["2020-03":END]; f = Q.shift(-5) / Q - 1
def state(d):
    w = M[(M.date + pd.Timedelta(days=1) > d) & (M.date <= d + pd.Timedelta(days=10))]
    return "no report (put sold)" if w.empty else "skipped, all 4/4" if (w.prev == 4).all() else "skipped, some under 4/4"
S = pd.DataFrame({"f": f, "s": [state(d) for d in Q.index]}).dropna()
print((S.groupby("s").f.agg(days="size", mean="mean", fall3=lambda z: (z <= -.03).mean(), worst="min") * [1, 100, 100, 100]).round(2).to_string())
