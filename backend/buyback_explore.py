#!/usr/bin/env python3
"""Explore the share-count shrinker + low vol + large cap book (lead from buyback_book_perfect.py) further.
1. Controls on the live stack (20% replaced): book vs SPY, SPLV, USMV and the same cuts without the shrink filter.
2. Regression of monthly book returns on SPY + SPLV (and on the no-filter control).
3. Robustness grid: shrink threshold x holding (3/6/12 months, overlapping quarterly tranches) x sector neutral x earnings
   yield filter, picked on 2010-23, judged on 2024+; each cell vs its own no-filter control.
4. Tails: without top 5 / top 10% name-quarters, top months, by year.
Inputs in _bb/: buyback_panel.csv, monthly_px.json (buyback_backtest.py), ni_frames.json, etf_px.json (buyback_explore_prep.py),
sic.json (buyback_explore_sic.py). Run: deck-stack exec backend -- python -u buyback_explore.py"""
import os, json, itertools, bisect
import numpy as np, pandas as pd

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine/.cache/backend/bb")
SIDE, MID = 0.001, "2024"
rng = np.random.default_rng(0)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40); pd.set_option("display.max_rows", 200)

px = json.load(open(os.path.join(D, "monthly_px.json")))
d = pd.read_csv(os.path.join(D, "buyback_panel.csv"), parse_dates=["fd"])
d = d[d.t.isin(px.keys())].reset_index(drop=True)
A = pd.DataFrame({t: pd.Series({pd.Timestamp(k): v[1] for k, v in px[t].items()}) for t in set(d.t) | {"SPY"}}).sort_index()
A.index = A.index + pd.offsets.MonthEnd(0)
A = A[~A.index.duplicated(keep="last")]
MR = A.pct_change(fill_method=None)
E = json.load(open(os.path.join(D, "etf_px.json")))
ER = pd.DataFrame({t: pd.Series({pd.Timestamp(k) + pd.offsets.MonthEnd(0): v for k, v in E[t].items()}) for t in E}).sort_index()
ER = ER[~ER.index.duplicated(keep="last")].pct_change(fill_method=None)


def feat(g):
    h = A.loc[:g.name].iloc[-13:][g.t]
    vol = h.pct_change(fill_method=None).std().where(h.notna().sum() == 13)
    return pd.DataFrame({"vol": vol.values, "size": np.log(g.mcap.values)}, index=g.index)
d = d.join(d.groupby("fd", group_keys=False).apply(feat))

# earnings yield: last calendar-year net income whose 10-K is out by fd (CY y-1 from April, else y-2), over market cap
ni = json.load(open(os.path.join(D, "ni_frames.json")))
d["ey"] = [ni.get(str(f.year - 1 if f.month >= 4 else f.year - 2), {}).get(str(c), np.nan) / m
           for f, c, m in zip(d.fd, d.cik, d.mcap)]
# sector from SIC (SEC submissions), coarse buckets
sic = json.load(open(os.path.join(D, "sic.json")))
EDGES = [(100, "other"), (1000, "materials"), (1300, "energy"), (1400, "materials"), (1500, "industrials"), (2000, "staples"),
         (2200, "discretionary"), (2400, "materials"), (2830, "health"), (2840, "materials"), (2900, "energy"), (3000, "industrials"),
         (3570, "tech"), (3580, "industrials"), (3600, "tech"), (3700, "industrials"), (3711, "discretionary"), (3717, "industrials"),
         (3841, "health"), (3852, "industrials"), (4000, "industrials"), (4800, "communication"), (4900, "utilities"),
         (5000, "industrials"), (5200, "discretionary"), (6000, "financials"), (6798, "real estate"), (6799, "financials"),
         (7000, "services"), (7370, "tech"), (7380, "services"), (8000, "health"), (8100, "services")]
KEYS = [e[0] for e in EDGES]
def sector(c):
    s = sic.get(str(c))
    if not s:
        return "unknown"
    return EDGES[max(bisect.bisect_right(KEYS, int(s)) - 1, 0)][1]
d["sec"] = [sector(c) for c in d.cik]
print("sector coverage:", round((d.sec != "unknown").mean(), 3), d.sec.value_counts().to_dict())
print("ey coverage:", round(d.ey.notna().mean(), 3))
FDS = sorted(d.fd.unique())


def cutq(g, f, frac, low):
    r = g.groupby("fd")[f].rank(pct=True)
    return g[(r <= frac) if low else (r > 1 - frac)]


def weights(g, sn):
    """Equal weight, or sector neutral: sector weights of the all-stock large-third universe, equal inside a sector."""
    if not sn:
        return pd.Series(1.0 / len(g), index=g.t.values)
    uni = LARGE[LARGE.fd == g.fd.iloc[0]].sec.value_counts(normalize=True)
    cnt = g.sec.value_counts()
    w = pd.Series(uni.reindex(g.sec).values / cnt.reindex(g.sec).values, index=g.t.values)
    w = w.fillna(0)
    return w / w.sum() if w.sum() > 0 else pd.Series(1.0 / len(g), index=g.t.values)


def book(sel, H=3, sn=False, nq=False):
    """Monthly returns: a tranche formed at every quarterly fd, held H months buy and hold (no-price names go to cash),
    H/3 overlapping tranches with equal capital. Cost 10 bp a side on each tranche's turnover vs the tranche it replaces."""
    tr, prev, nqr = {}, {}, []
    by = dict(tuple(sel.groupby("fd")))
    for i, fd in enumerate(FDS):
        months = [fd + pd.offsets.MonthEnd(k) for k in range(1, H + 1)]
        months = [m for m in months if m in MR.index]
        g = by.get(fd)
        if g is None or len(g) == 0 or not months:
            tr[fd] = pd.Series(0.0, index=months); prev[i % (H // 3)] = {}
            continue
        w = weights(g, sn).groupby(level=0).sum()
        r = MR.loc[months, w.index]
        dead = r.isna().cummax()
        v = (1 + r.where(~dead, 0.0)).cumprod()
        V = (v * w).sum(axis=1)
        ret = V / V.shift(1, fill_value=1.0) - 1
        p = prev.get(i % (H // 3), {})
        ret.iloc[0] -= SIDE * sum(abs(w.get(t, 0) - p.get(t, 0)) for t in set(w.index) | set(p))
        prev[i % (H // 3)] = (v.iloc[-1] * w / V.iloc[-1]).to_dict()
        tr[fd] = ret
        if nq and H == 3 and len(months) == 3:
            nqr += [(fd, t, x) for t, x in (v.iloc[-1] - 1).items()]
    s = pd.concat(tr.values(), axis=1).mean(axis=1).sort_index().loc["2010-04":]
    return (s, pd.DataFrame(nqr, columns=["fd", "t", "r"])) if nq else s


def st(s):
    s = s.dropna()
    if len(s) < 6 or s.std() == 0:
        return (np.nan, np.nan, np.nan)
    eq = (1 + s).cumprod()
    return (round((eq.iloc[-1] ** (12 / len(s)) - 1) * 100, 1), round(s.mean() / s.std() * 12 ** .5, 2),
            round(((eq / eq.cummax().clip(lower=1)).min() - 1) * 100, 1))


fmt = lambda t: " / ".join(f"{x}" for x in t)
IS, OOS = ("2010", "2023"), (MID, None)
cut = lambda s, w: s.loc[w[0]:w[1]] if w[1] else s.loc[w[0]:]
LARGE = cutq(d, "size", .33, False)


def select(thr, ey=None, H=3, sn=False):
    g = d if thr is None else d[d.ns < thr]
    if ey == "ey>0":
        g = g[g.ey > 0]
    elif ey == "ey top half":
        g = g[g.ey.notna()]
        g = g[g.groupby("fd").ey.rank(pct=True) > .5]
    return cutq(cutq(g, "vol", .5, True), "size", .33, False)


# ---------- 3. robustness grid ----------
rows, S = [], {}
THR = (0.0, -.01, -.02, -.03, -.04, -.06)
for thr, H, sn, ey in itertools.product(THR + (None,), (3, 6, 12), (False, True), (None, "ey>0", "ey top half")):
    g = select(thr, ey)
    s = book(g, H, sn)
    S[(thr, H, sn, ey)] = s
    rows.append(dict(thr="all (control)" if thr is None else thr, H=H, sn=sn, ey=ey or "-", n=int(g.groupby("fd").size().median()),
                     **{f"IS {k}": v for k, v in zip(("cagr", "sh", "dd"), st(cut(s, IS)))},
                     **{f"OOS {k}": v for k, v in zip(("cagr", "sh", "dd"), st(cut(s, OOS)))}))
R = pd.DataFrame(rows)
for c in ("IS", "OOS"):
    ctl = R[R.thr == "all (control)"].set_index(["H", "sn", "ey"])[f"{c} sh"]
    R[f"{c} sh vs control"] = (R[f"{c} sh"] - ctl.reindex(pd.MultiIndex.from_frame(R[["H", "sn", "ey"]])).values).round(2)
G = R[R.thr != "all (control)"]
print(f"\n== grid: {len(G)} variants + {len(R) - len(G)} no-filter controls; sorted by in-sample Sharpe ==")
print(R.sort_values("IS sh", ascending=False).to_string(index=False))
for col in ("thr", "H", "sn", "ey"):
    print(f"\nplateau by {col} (median over the rest, shrink variants only):")
    print(G.groupby(col)[["IS sh", "OOS sh", "IS sh vs control", "OOS sh vs control"]].median().round(2).to_string())
print("\nshare of variants beating their no-filter control: IS", round((G["IS sh vs control"] > 0).mean(), 2),
      "OOS", round((G["OOS sh vs control"] > 0).mean(), 2))
bi = G.sort_values("IS sh", ascending=False).iloc[0]
BEST = (bi.thr, bi.H, bi.sn, None if bi.ey == "-" else bi.ey)
print("IS pick:", BEST)

PICK = (-.02, 3, False, None)  # the rule from buyback_book_perfect.md
CTL = (None, 3, False, None)   # same cuts, no shrink filter
pick, ctl = S[PICK], S[CTL]

# ---------- placebo: same count of random names from the large low-vol pool ----------
pool = select(None)
npk = select(-.02).groupby("fd").size()
pl = []
for _ in range(200):
    g = pool.loc[[i for fd, x in pool.groupby("fd") for i in rng.choice(x.index, min(len(x), int(npk.get(fd, 0))), replace=False)]]
    s = book(g)
    pl.append((st(cut(s, IS))[1], st(cut(s, OOS))[1]))
pl = np.array(pl)
print(f"\nplacebo (200 random same-count books from the no-filter pool): IS Sharpe median {np.median(pl[:, 0]):.2f}, "
      f"95th {np.percentile(pl[:, 0], 95):.2f}, pick {st(cut(pick, IS))[1]} p={np.mean(pl[:, 0] >= st(cut(pick, IS))[1]):.2f}; "
      f"OOS median {np.median(pl[:, 1]):.2f}, 95th {np.percentile(pl[:, 1], 95):.2f}, pick {st(cut(pick, OOS))[1]} "
      f"p={np.mean(pl[:, 1] >= st(cut(pick, OOS))[1]):.2f}")

# ---------- 1. controls alone and on the live stack ----------
spy, splv, usmv = MR["SPY"].loc["2010-04":], ER["SPLV"], ER["USMV"]
SL = {"shrinker book (pick)": pick, "same cuts, no shrink filter": ctl, f"IS grid pick {BEST}": S[BEST],
      "SPY": spy, "SPLV": splv, "USMV": usmv}
print("\n== sleeves alone (CAGR / Sharpe / maxDD), 2011-06..2023 | 2024+ ==")
for n, s in SL.items():
    print(f"  {n:45s} {fmt(st(s.loc['2011-06':'2023']))} | {fmt(st(cut(s, OOS)))}")
stk = pd.read_csv("_stack_equity.csv", index_col=0, parse_dates=True)["A+3D take 4x, wait"]
sm = stk.resample("ME").last().pct_change().dropna()
print(f"\n== 20% of the live stack replaced (monthly; all | IS 2020-03..2023 | OOS 2024+) ==")
print(f"  stack alone {fmt(st(sm))} | {fmt(st(sm[:'2023']))} | {fmt(st(sm[MID:]))}")
for n, s in SL.items():
    b = s.reindex(sm.index)
    for k in (.1, .2, .3):
        m = (1 - k) * sm + k * b
        print(f"  {n:45s} k {k}: corr {sm.corr(b):.2f}  {fmt(st(m))} | {fmt(st(m[:'2023']))} | {fmt(st(m[MID:]))}")

# ---------- 2. regressions ----------
def ols(y, X, name):
    df = pd.concat([y.rename("y")] + [x.rename(n) for n, x in X.items()], axis=1).dropna()
    Xm = np.column_stack([np.ones(len(df))] + [df[n] for n in X])
    b, *_ = np.linalg.lstsq(Xm, df.y.values, rcond=None)
    e = df.y.values - Xm @ b
    se = np.sqrt(np.diag(np.linalg.inv(Xm.T @ Xm)) * (e @ e) / (len(df) - Xm.shape[1]))
    print(f"  {name}: n {len(df)}, alpha {b[0] * 1200:+.2f}%/yr t {b[0] / se[0]:+.2f}, "
          + ", ".join(f"beta {n} {b[i + 1]:.2f} (t {b[i + 1] / se[i + 1]:.1f})" for i, n in enumerate(X)) + f", R2 {1 - e.var() / df.y.var():.2f}")
print("\n== regressions, monthly raw returns (no risk-free available; alpha includes the T-bill rate times (1 - sum of betas)) ==")
for wn, w in (("IS 2011-06..2023", ("2011-06", "2023")), ("OOS 2024+", OOS)):
    print(wn)
    ols(cut(pick, w), {"SPY": spy, "SPLV": splv}, "pick on SPY + SPLV")
    ols(cut(pick, w), {"SPY": spy, "USMV": usmv}, "pick on SPY + USMV")
    ols(cut(pick, w), {"SPY": spy, "control": ctl}, "pick on SPY + no-filter control")
    ols(cut(pick - ctl, w), {"SPY": spy}, "pick minus control on SPY")

# ---------- 4. tails ----------
def drop_tail(s, n):
    s = s.dropna()
    return s.drop(s.nlargest(n).index)
print("\n== months: sum % / Sharpe, all months | without top 5 | without top 10% ==")
for n, s in (("pick", pick), ("control", ctl), ("pick minus control", pick - ctl), ("pick minus SPY", pick - spy)):
    for wn, w in (("IS", IS), ("OOS", OOS)):
        x = cut(s, w).dropna()
        parts = [x, drop_tail(x, 5), drop_tail(x, max(1, len(x) // 10))]
        print(f"  {n:20s} {wn:3s} n {len(x)} " + " | ".join(f"{p.sum() * 100:+.1f} / {p.mean() / p.std() * 12 ** .5:.2f}" for p in parts)
              + f"  median {x.median() * 100:+.2f}")
print("\n== name-quarters: book rebuilt without the best name-quarters (CAGR / Sharpe / maxDD) ==")
for n, key in (("pick", PICK), ("control", CTL)):
    g = select(key[0])
    _, NQ = book(g, nq=True)
    for wn, w in (("IS", IS), ("OOS", OOS)):
        sub = NQ[(NQ.fd >= w[0]) & ((NQ.fd <= w[1] + "-12-31") if w[1] else True)]
        out = [fmt(st(cut(book(g), w)))]
        for k in (5, max(1, len(sub) // 10)):
            top = set(map(tuple, sub.nlargest(k, "r")[["fd", "t"]].values))
            g2 = g[~pd.Series(list(zip(g.fd, g.t)), index=g.index).isin(top)]
            out.append(fmt(st(cut(book(g2), w))))
        print(f"  {n:8s} {wn:3s} name-quarters {len(sub)}: all {out[0]} | without top 5 {out[1]} | without top 10% {out[2]}")
print("\n== by year, % ==")
Y = pd.DataFrame({"pick": pick, "control": ctl, "SPY": spy, "SPLV": splv}).loc["2010-04":]
Y = (1 + Y).groupby(Y.index.year).prod() - 1
Y["pick - control"], Y["pick - SPLV"] = Y.pick - Y.control, Y.pick - Y.SPLV
print((Y * 100).round(1).to_string())
