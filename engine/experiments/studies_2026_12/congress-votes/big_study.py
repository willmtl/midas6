#!/usr/bin/env python3
"""Every mapped law x floor action x stock. Usage: big_study.py events.csv prices.csv outdir
Day 0 = first session closing after the vote. abn = return minus lagged 120-day betas to SPY and the sector ETF.
Signed numbers: + means the stock moved the way the vote implied. Placebo: every law moved together to a random date within a year."""
import sys, json
import numpy as np, pandas as pd
from law_stock_map import rows, ROW_START, LISTED, FIRST
ev = pd.read_csv(sys.argv[1], parse_dates=["ts"]); ev["text"] = ev.text.fillna(""); px = pd.read_csv(sys.argv[2], index_col=0); px.index = pd.to_datetime(px.index)
OUT = sys.argv[3]; px = px[px.SPY.notna() & (px.index < "2026-12-28")]
for t, d in LISTED.items():
    if t in px: px.loc[px.index < d, t] = np.nan
R = px.pct_change(fill_method=None); idx = px.index; W, LAG, T = 120, 11, len(idx)
EARLY = {f"{y}-07-03" for y in range(2013, 2027)} | {f"{y}-12-24" for y in range(2013, 2027)} | {str((pd.Timestamp(y, 11, 1) + pd.offsets.WeekOfMonth(week=3, weekday=3) + pd.Timedelta(days=1)).date()) for y in range(2013, 2027)}
def abnormal(t, sec):
    F = {"m": R.SPY}
    if sec and sec != t: F["s"] = R[sec] - R.SPY
    F = pd.DataFrame(F); y = R[t]; ok = y.notna() & F.notna().all(axis=1); F, y = F.where(ok), y.where(ok); k = list(F)
    r = lambda x: x.rolling(W, min_periods=60).mean()
    mu, my = {a: r(F[a]) for a in k}, r(y)
    S = np.stack([np.stack([(r(F[a]*F[b]) - mu[a]*mu[b]).values for b in k], -1) for a in k], -2)
    c = np.stack([(r(F[a]*y) - mu[a]*my).values for a in k], -1); b = np.full(c.shape, np.nan)
    g = np.isfinite(S).all((1, 2)) & np.isfinite(c).all(1); b[g] = np.linalg.solve(S[g], c[g][..., None])[..., 0]
    b = pd.DataFrame(b, index=idx, columns=k).shift(LAG); return y - (b * F).sum(axis=1, min_count=len(k))
A, Z = {}, {}
for _, _, tk, sec, _ in rows:
    for t in tk:
        if t in R and (t, sec) not in A:
            a = abnormal(t, sec); A[t, sec] = a.values; Z[t, sec] = (a / a.rolling(W, min_periods=60).std().shift(LAG)).values
def day0(ts, timed):
    d = ts.normalize(); p = idx.searchsorted(d)
    if p < T and idx[p] == d and timed and ts.hour >= (13 if str(d.date()) in EARLY else 16): p += 1
    return p
def car(a, p, lo, hi):
    if p + lo < 0 or p + hi >= T: return np.nan
    v = a[p+lo:p+hi+1]; return 100 * v.sum() if np.isfinite(v).all() else np.nan
ev = ev[ev.bill.isin({r[0] for r in rows})].copy(); ev["p"] = [day0(t, k) for t, k in zip(ev.ts, ev.timed)]
def need(e):
    n = (e.yea or 0) + (e.nay or 0)
    if not np.isfinite(e.yea): return np.nan
    if e.kind == "override" or "suspend the rules" in e.text.lower(): return n * 2 / 3
    if (e.kind == "cloture" and e.chamber == "Senate") or "60 votes" in e.text.lower() or "not having achieved" in e.text.lower(): return 60
    return n / 2
ev["margin"] = [e.yea - need(e) if e.kind not in ("law", "committee", "veto") else np.nan for e in ev.itertuples()]
out = []
for e in ev.itertuples():
    for bill, sg, tk, sec, name in rows:
        if bill != e.bill or e.date < ROW_START.get((bill, name), "0") or e.p >= T: continue
        d = sg * (1 if e.ok else -1)
        for t in tk:
            if (t, sec) not in A: continue
            a, z = A[t, sec], Z[t, sec]; p = e.p
            if not np.isfinite(z[p]): continue
            h = np.abs(z[max(0, p-250):p]); h = h[np.isfinite(h)]; P = px[t].values
            raw = lambda i, j: 100 * (P[j] / P[i] - 1) if i >= 0 and j < T else np.nan
            out.append(dict(law=name, bill=bill, kind=e.kind, ok=e.ok, chamber=e.chamber, vote=e.ts, timed=e.timed, yea=e.yea, nay=e.nay, margin=e.margin, amended=int("amend" in e.text.lower()),
                stock=t, sector=sec, implied=d, day=str(idx[p].date()), p=p, raw_day=raw(p-1, p), abn_day=100*a[p], z=z[p], rank=(h > abs(z[p])).mean() if len(h) > 60 else np.nan,
                before10=car(a, p, -10, -1), after5=car(a, p, 1, 5), after21=car(a, p, 1, 21), after63=car(a, p, 1, 63), raw5=raw(p, p+5), raw21=raw(p, p+21)))
D = pd.DataFrame(out).drop_duplicates(["law", "stock", "day", "implied", "ok"]).reset_index(drop=True)
D["cl"] = np.where(D.kind.isin(["amendment", "nomination"]), D.day, D.bill); D["batch"] = np.where(D.bill.isin(FIRST), 1, 2)   # cl: votes that share a day count once
D.drop(columns="p").round(3).to_csv(OUT + "/all_law_vote_stock.csv", index=False)
floor = ~D.kind.isin(["committee", "law"])
print("pairs", len(D), "| floor", floor.sum(), "| laws", D.law.nunique(), "| bills", D.bill.nunique(), "| votes", D[["bill", "vote"]].drop_duplicates().shape[0], "| stocks", D.stock.nunique())
rng = np.random.default_rng(11); N = 1500
def tcl(v, c):                                   # t-stat on law averages
    m = v.groupby(c).mean(); return m.mean() / (m.std(ddof=1) / len(m)**.5) if len(m) > 4 else np.nan
CS = {k: (np.r_[0, np.nancumsum(a)], np.r_[0, np.cumsum(~np.isfinite(a))]) for k, a in A.items()}
def placebo(S, lo, hi, signed=True):
    obs = []; g = S.groupby("cl").ngroup().values; sh = rng.integers(-250, 251, (N, g.max() + 1)); tot = np.zeros(N); cnt = np.zeros(N); o = 0; no = 0
    for i, (t, sec, p, d) in enumerate(zip(S.stock, S.sector, S.p, S.implied)):
        if signed and d == 0: continue
        if isinstance(sec, float): sec = ""
        c, b = CS[t, sec]; q = p + sh[:, g[i]]; l, h = q + lo, q + hi + 1; ok = (l >= 0) & (h <= T); l, h = l.clip(0, T), h.clip(0, T); ok &= b[h] == b[l]
        x = 100 * (c[h] - c[l]) * d; tot += np.where(ok, x, 0); cnt += ok
        if p + lo >= 0 and p + hi < T and b[p+hi+1] == b[p+lo]: o += 100 * (c[p+hi+1] - c[p+lo]) * d; no += 1
    nul = tot / np.maximum(cnt, 1); o /= max(no, 1); return o, no, nul.mean(), nul.std(), (1 + (np.abs(nul - nul.mean()) >= abs(o - nul.mean())).sum()) / (N + 1)
G = {"all floor votes": floor, "House passage": floor & D.kind.eq("passage") & D.chamber.eq("House") & D.ok.eq(1), "Senate passage": floor & D.kind.eq("passage") & D.chamber.eq("Senate") & D.ok.eq(1),
     "final agreement": D.kind.eq("concur") & D.ok.eq(1), "cloture passed": D.kind.eq("cloture") & D.ok.eq(1), "failed votes": floor & D.ok.eq(0) & D.kind.ne("veto"), "vetoes": D.kind.eq("veto"),
     "close (within 5)": floor & D.margin.abs().le(5), "lopsided": floor & D.margin.gt(5), "committee approval": D.kind.eq("committee"), "signed into law": D.kind.eq("law"),
     "passed with amendment": floor & D.ok.eq(1) & D.amended.eq(1), "passed clean": floor & D.ok.eq(1) & D.amended.eq(0),
     "first 280 bills": floor & D.batch.eq(1), "newly matched, all": floor & D.batch.eq(2), "new: bills": floor & D.batch.eq(2) & ~D.kind.isin(["amendment", "nomination"]), "new: amendments": D.kind.eq("amendment"), "new: confirmations": D.kind.eq("nomination"),
     "new: final agreement": D.kind.eq("concur") & D.ok.eq(1) & D.batch.eq(2),
     "2013-2019": floor & (D.day < "2020"), "2020-2026": floor & (D.day >= "2020")}
tab = []
for n, m in G.items():
    S = D[m]; u = S[S["rank"].notna()]; big = (u["rank"] < .05)
    r = dict(group=n, pairs=len(S), laws=S.law.nunique(), big_day_pct=round(100*big.mean(), 1), big_t=round(tcl(big.astype(float) - .05, u.cl), 2))
    for lab, lo, hi in [("before10", -10, -1), ("day0", 0, 0), ("after5", 1, 5), ("after21", 1, 21)]:
        o, k, mu, sd, pv = placebo(S, lo, hi); r[lab] = round(o, 2); r[lab+"_p"] = round(pv, 3)
    tab.append(r)
Tb = pd.DataFrame(tab); pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 200); print(Tb.to_string(index=False)); Tb.to_csv(OUT + "/group_results.csv", index=False)
# follow or fade a big vote-day move; compared with the same rule on the same stocks' ordinary days
F = D[floor].drop_duplicates(["stock", "sector", "day"]); print("\nafter a big vote-day move (|z|>2), return in the direction of that move")
for lab, hi in [("5d", 5), ("21d", 21)]:
    S = F[F.z.abs() > 2]; v = np.array([car(A[t, s], p, 1, hi) * np.sign(z) for t, s, p, z in zip(S.stock, S.sector, S.p, S.z)]); ok = np.isfinite(v)
    base = []
    for (t, s) in {(t, s) for t, s in zip(F.stock, F.sector)}:
        a, z = A[t, s], Z[t, s]; q = np.where(np.abs(z) > 2)[0]; base += [car(a, p, 1, hi) * np.sign(z[p]) for p in q[q > 250]]
    print(lab, "vote days n", ok.sum(), "laws", S.law[ok].nunique(), "mean", round(v[ok].mean(), 2), "median", round(np.median(v[ok]), 2), "hit", round(100*(v[ok] > 0).mean()), "t_law", round(tcl(pd.Series(v[ok]), S.law[ok].values), 2), "| ordinary days mean", round(np.nanmean(base), 2), "n", len(base))
