"""Daily-bar test of the rules in the Martin Luk podcast summary (x.com/brkoutgeek/status/2137180603426771304).
usage: study.py <dir of parquet batches> <out dir>
Prices: Yahoo, split/dividend-adjusted. Universe: today's S&P 1500 lists + extras (survivors, so levels are flattered; every signal is
therefore scored against same-date stocks of the same state). Eligible: price >= $5, prior 50d median dollar volume >= $100M (his floor).
Entry = next open. IS = signals to 2020, OOS = 2021+. t-stats from monthly means of date-averaged excess."""
import sys, glob, numpy as np, pandas as pd
P, OUT = sys.argv[1], sys.argv[2]
EXTRA = set("QQQ SPY IWM SMH".split())
ema = lambda s, n: s.ewm(span=n, adjust=False).mean()
COST = 0.0010   # round trip

def trade(o, h, l, c, e9, stop, i, side, H=20):
    """enter open[i+1]; stop checked first, gap fills at the open; long exits at the first close under the 9 EMA (short: over); max H"""
    n = len(c)
    if i + 1 >= n: return np.nan, np.nan, np.nan
    e, s = o[i+1], stop
    if side * (e - s) <= 0: return np.nan, np.nan, np.nan          # opened through the stop: no trade
    risk = max(abs(e - s) / e, 0.002)
    for j in range(i + 1, min(i + 1 + H, n)):
        if (l[j] <= s) if side > 0 else (h[j] >= s):
            x = min(o[j], s) if side > 0 else max(o[j], s); break
        x = c[j]
        if j > i + 1 and side * (c[j] - e9[j]) < 0: break
    else:
        if i + H >= n: return np.nan, np.nan, np.nan
    r = side * (x / e - 1) - COST
    return r, r / risk, j - i

def feats(t, d):
    d = d.sort_values("date").drop_duplicates("date").set_index("date")
    d = d[(d[["open", "high", "low", "close"]] > 0).all(axis=1)]
    if len(d) < 300: return None
    m = d.adjclose / d.close; dv = d.close * d.volume; px = d.close
    o, h, l, c = d.open * m, d.high * m, d.low * m, d.close * m
    e9, e21, e50, e150 = (ema(c, k) for k in (9, 21, 50, 150))
    adr = (h / l - 1).rolling(20).mean(); hi63 = c.rolling(63).max(); hi252 = c.rolling(252, min_periods=200).max()
    f = pd.DataFrame(index=d.index)
    f["elig"] = (px >= 5) & (dv.rolling(50).median().shift() >= 1e8) & (np.arange(len(d)) >= 252)
    f["lead"] = (c > e50) & (c > e150); f["lag"] = (c < e50) & (c < e150)
    f["r63"] = c / c.shift(63) - 1
    gap = (o / c.shift() - 1 >= .04) & (d.volume >= 2 * d.volume.rolling(50).mean().shift())
    f["gap60"] = gap.rolling(60).max() > 0
    f["fresh"] = (c >= hi63).rolling(20).max().shift() > 0
    up = (e50 > e50.shift(5))
    for k, e in ((9, e9), (21, e21)):   # undercut and reclaim, on the daily bar
        f[f"ur{k}"] = f.lead & up & f.fresh & (e > e.shift(3)) & (c.shift() > e.shift()) & (l < e) & (c > e) & (c > o)
        f[f"nr{k}"] = f.lead & up & f.fresh & (e > e.shift(3)) & (c.shift() > e.shift()) & (l < e) & (c <= e)   # undercut, no reclaim
    f["tight"] = (pd.concat([e9, e21, e50], axis=1).max(axis=1) / pd.concat([e9, e21, e50], axis=1).min(axis=1) - 1) < 1.5 * adr
    # breakout = first close above the prior 63d high in 10 sessions
    bo = c > hi63.shift(); f["bo"] = bo & ~(bo.shift().rolling(10).max() > 0)
    # parabolic past: some day in the last 252 with +100% in 126 sessions, then a >= 25% fall from the peak close, now within 10% of or above that peak
    para = (c / c.shift(126) - 1 >= 1.0)
    f["parpast"] = para.rolling(252, min_periods=1).max() > 0
    since = ((c / hi252 - 1 <= -.25) & f.parpast).rolling(120).max().shift() > 0      # fell 25% from its high after the run
    f["fake"] = f.bo & f.parpast & since & (c >= .85 * hi252)
    f["bo_par"] = f.bo & f.parpast & ~since
    # first bounce into a declining 50 EMA: >= 5 straight closes below, had been >= 50% up in the prior 126d peak run, tags the EMA, closes back under
    below = c < e50
    f["b50"] = (below.rolling(5).sum().shift() == 5) & (below.rolling(60).sum().shift() < 40) & (e50 < e50.shift(5)) & (h >= e50) & (c < e50)
    f["gapup"] = o > c.shift()
    f["wasleader"] = (c / c.shift(126) - 1).rolling(63).max() >= .5
    # parabolic extension: distance above the 45-session (weekly 9) EMA in average daily ranges
    e45 = ema(c, 45); f["ext"] = (c / e45 - 1) / adr; f["ext10"] = (f.ext >= 10) & (f.r63 > 0); f["ext7"] = (f.ext >= 7) & (f.r63 > 0)
    f["extfail"] = (f.ext.shift() >= 7) & (o > c.shift()) & (c < o) & (c < c.shift())   # gap up that fails, after an extreme extension
    for H in (3, 5, 10, 20): f[f"f{H}"] = c.shift(-H) / o.shift(-1) - 1
    f["t"] = t
    A = [x.values for x in (o, h, l, c, e9)]
    rng = np.random.default_rng(sum(ord(x) * 31 ** i for i, x in enumerate(t)))
    ctl = f.elig & f.lead & (rng.random(len(f)) < .06); ctls = f.elig & f.lag & (rng.random(len(f)) < .06)
    tr = []
    for name, mask, side in (("ur9", f.ur9, 1), ("ur21", f.ur21, 1), ("control_leader_day", ctl, 1), ("b50", f.b50, -1), ("fake", f.fake, -1),
                             ("extfail", f.extfail, -1), ("control_laggard_day", ctls, -1)):
        for i in np.flatnonzero((mask & f.elig).values):
            r, R, hold = trade(*A, (A[2] if side > 0 else A[1])[i], i, side)
            tr.append((name, t, d.index[i], r, R, hold))
    return f[f.elig], tr, c

D = pd.concat([pd.read_parquet(x) for x in sorted(glob.glob(P + "/*.parquet"))])
D = D[D.date < "2026-12-28"]                       # the last bar is still open
F, T, C = [], [], {}
for t, d in D.groupby("ticker"):
    r = feats(t, d)
    if r is None: continue
    C[t] = r[2]
    if t in EXTRA: continue
    F.append(r[0]); T += r[1]
F = pd.concat(F).reset_index().rename(columns={"index": "date"}); T = pd.DataFrame(T, columns="sig t date r R hold".split()).dropna()
F["rs"] = F.groupby("date").r63.rank(pct=True)
print("eligible stock-days", len(F), "tickers", F.t.nunique(), "median names/day by year", F.groupby("date").size().groupby(lambda x: x.year).median().astype(int).to_dict())
q, w = C["QQQ"], C["IWM"]
lagm = (w / w.shift(20) - q / q.shift(20)); F["iwmlag"] = F.date.map(lagm < 0)
br = F.groupby("date").lead.mean(); F["br"] = F.date.map(br); F["brchg"] = F.date.map(br - br.shift(20))
qup = q > ema(q, 21); F["qup"] = F.date.map(qup)

def tm(x):  # x: date-indexed series
    m = x.groupby([x.index.year, x.index.month]).mean()
    return m.mean() / m.std() * len(m) ** .5 if len(m) > 5 else np.nan
rows = []
def ev(name, mask, ctrl, H=(3, 5, 10, 20)):
    for h in H:
        k = f"f{h}"; a = F[mask & F[k].notna()]; b = F[ctrl & ~mask & F[k].notna()].groupby("date")[k].mean()
        x = (a.set_index("date")[k] - a.date.map(b).values).dropna(); g = x.groupby(level=0).mean()
        rec = dict(signal=name, H=h, n=len(x), raw=a[k].mean() * 100, exc=x.mean() * 100, med=x.median() * 100, beat=(x > 0).mean() * 100, t=tm(g))
        for lab, s in (("IS", x.index.year <= 2020), ("OOS", x.index.year >= 2021)):
            y = x[s]; rec[lab + "_n"], rec[lab], rec[lab + "_t"] = len(y), y.mean() * 100, tm(y.groupby(level=0).mean())
        rows.append(rec)
top = F.rs >= .8
for k in (9, 21):
    u = F[f"ur{k}"]
    ev(f"L{k}: undercut+reclaim {k}EMA, leader", u, F.lead)
    ev(f"L{k}: same, top-20% 3m strength", u & top, F.lead & top)
    ev(f"L{k}: + high-volume gap in 60d", u & top & F.gap60, F.lead & top)
    ev(f"L{k}: + EMAs tight + QQQ>21EMA", u & top & F.tight & F.qup, F.lead & top)
    ev(f"L{k}: undercut, NO reclaim, top-20%", F[f"nr{k}"] & top, F.lead & top)
ev("BO: 63d breakout, top-20%", F.bo & top, F.lead & top)
ev("Fake: breakout after parabola + 25% drop", F.fake, F.bo & ~F.parpast)
ev("Fake: same, vs leaders", F.fake, F.lead)
ev("BO after parabola, no drop yet, vs leaders", F.bo_par, F.lead)
ev("S50: bounce into falling 50EMA", F.b50, F.lag)
ev("S50: same, ex-leader (+50% in 6m)", F.b50 & F.wasleader, F.lag)
ev("S50: same, ex-leader, gapped up", F.b50 & F.wasleader & F.gapup, F.lag)
ev("P: >= 7 ADR above weekly 9EMA", F.ext7, F.lead)
ev("P: >= 10 ADR above weekly 9EMA", F.ext10, F.lead)
ev("P: failed gap-up after >= 7 ADR", F.extfail, F.lead)
E = pd.DataFrame(rows).round(2); E.to_csv(OUT + "/events.csv", index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 200); print(E[E.H.isin((5, 20))].to_string(index=False))

T["p"] = np.where(T.date.dt.year <= 2020, "IS", "OOS"); T = T.merge(F[["t", "date", "rs", "gap60", "tight", "qup", "wasleader"]], on=["t", "date"], how="left")
def ts(g):
    s = g.sort_values("r").r; n = len(s); k = max(1, int(n * .05))
    return pd.Series(dict(n=n, win=(g.r > 0).mean() * 100, avg=g.r.mean() * 100, med=g.r.median() * 100, avgR=g.R.mean(), medR=g.R.median(), R_ge5=(g.R >= 5).mean() * 100,
                          ex_top5pct=s.iloc[:-k].mean() * 100, hold=g.hold.mean()))
print("\nMANAGED TRADES: next open, stop at signal-day low/high, exit on close through the 9 EMA, max 20 sessions, 10 bp round trip")
V = {"ur9 top20": T[(T.sig == "ur9") & (T.rs >= .8)], "ur21 top20": T[(T.sig == "ur21") & (T.rs >= .8)], "ur9 top20+gap": T[(T.sig == "ur9") & (T.rs >= .8) & (T.gap60)],
     "ur21 top20+gap": T[(T.sig == "ur21") & (T.rs >= .8) & (T.gap60)], "control leader day top20": T[(T.sig == "control_leader_day") & (T.rs >= .8)],
     "short b50 ex-leader": T[(T.sig == "b50") & T.wasleader], "short fake": T[T.sig == "fake"], "short extfail": T[T.sig == "extfail"], "control laggard day": T[T.sig == "control_laggard_day"]}
M = pd.concat({k: pd.concat({p: ts(g) for p, g in v.groupby("p")}, axis=1).T for k, v in V.items()}).round(2); print(M.to_string()); M.to_csv(OUT + "/trades.csv")

print("\nREGIME (as of close; next 20 sessions, entered next open)")
Z = pd.DataFrame({"iwmlag": lagm < 0, "brdown": (br - br.shift(20)) < -.10}).loc["2010":]
o1 = {}
for tk in ("QQQ",):
    c = C[tk]; Z[tk] = c.shift(-20) / c - 1
ld = F[F.lead & top].groupby("date").f20.mean(); Z["leaders"] = ld; ul = F[(F.ur9 | F.ur21) & top].groupby("date").f20.mean(); Z["pullbacks"] = ul
for a in ("iwmlag", "brdown"):
    for p, s in (("IS", Z.index.year <= 2020), ("OOS", Z.index.year >= 2021)):
        g = Z[s].groupby(a)[["QQQ", "leaders", "pullbacks"]]; print(a, p, (g.mean() * 100).round(2).to_dict("index"), g.size().to_dict())
F[["date", "t", "ur9", "ur21", "bo", "fake", "b50", "wasleader", "extfail", "ext7", "ext10", "rs", "f5", "f20"]].query("fake or extfail or ext10").to_csv(OUT + "/rare_events.csv", index=False)
