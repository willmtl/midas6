#!/usr/bin/env python3
"""Perfect the buyback cash top-5 + low volatility + large cap book (lead from buyback_combo.py, picked on 2021-23 only).
Same panel (_bb/buyback_panel.csv, point-in-time SEC XBRL, formed 3 months after quarter end, mcap >= $300M, price >= $5),
extended back to 2010 with price-only cuts (12m vol, size) so the rule meets 11 years it was never fitted on.
Grid: base x vol cut x size cut x weighting, picked on 2010-2023 quarters, judged on 2024+. Monthly book returns from
monthly_px adj close (buy and hold inside the quarter), cost 10 bp per side on actual turnover.
Delisted names: monthly_px stops; the missing months count at DELIST (0 = cash, -0.3 = haircut) to bound survivor bias.
Also: placebo (same cuts, random names), tail cuts (best quarters, top name-quarters), and a sleeve on the live stack
("A+3D take 4x, wait" in _stack_equity.csv), sleeve weight picked on 2020-03..2023.
Run: deck-stack exec backend -- python -u buyback_book_perfect.py"""
import os, json, itertools
import numpy as np, pandas as pd

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine/.cache/backend/bb")
SIDE, MID = 0.001, "2024"
rng = np.random.default_rng(0)

px = json.load(open(os.path.join(D, "monthly_px.json")))
d = pd.read_csv(os.path.join(D, "buyback_panel.csv"), parse_dates=["fd"])
d = d[d.t.isin(px.keys())].reset_index(drop=True)
A = pd.DataFrame({t: pd.Series({pd.Timestamp(k): v[1] for k, v in px[t].items()}) for t in set(d.t) | {"SPY"}}).sort_index()
A.index = A.index + pd.offsets.MonthEnd(0)
A = A[~A.index.duplicated(keep="last")]
MR = A.pct_change(fill_method=None)

# price-only features at formation (no look-ahead: data up to fd)
def feat(g):
    fd = g.name
    h = A.loc[:fd].iloc[-13:][g.t]
    full = h.notna().sum() == 13
    vol = h.pct_change(fill_method=None).std().where(full)
    return pd.DataFrame({"vol": vol.values, "size": np.log(g.mcap.values)}, index=g.index)
d = d.join(d.groupby("fd", group_keys=False).apply(feat))
q = lambda col, n: d.groupby("fd")[col].transform(lambda v: pd.qcut(v.rank(method="first"), n, labels=False) + 1
                                                   if v.notna().sum() >= 25 else v * np.nan)
d["pbq"], d["rpq"] = q("pb", 5), q("rp", 5)


def book_months(sel, w="eq", delist=0.0):
    """Monthly returns of the quarterly book. sel: rows of d (one per name per fd)."""
    out, prev = {}, {}
    fds = sorted(d.fd.unique())
    for i, fd in enumerate(fds):
        g = sel[sel.fd == fd]
        months = [fd + pd.offsets.MonthEnd(k) for k in (1, 2, 3)]
        if len(g) == 0:
            for m in months:
                out[m] = 0.0
            prev = {}
            continue
        ww = pd.Series(1.0, index=g.t.values) if w == "eq" else pd.Series(1 / g.vol.values, index=g.t.values).fillna(0)
        ww = ww.groupby(level=0).sum()
        ww /= ww.sum()
        cost = SIDE * (sum(abs(ww.get(t, 0) - prev.get(t, 0)) for t in set(ww.index) | set(prev)))
        val, cash = ww.copy(), 0.0
        for k, m in enumerate(months):
            if m not in MR.index:
                break
            r = MR.loc[m, val.index]
            dead = r.isna() & (val > 0)
            tot = val.sum() + cash
            cash += (val[dead] * (1 + delist)).sum()  # a name with no price: haircut once, then cash until rebalance
            val = (val * (1 + r.fillna(0.0))).where(~dead, 0.0)
            out[m] = (val.sum() + cash) / tot - 1 - (cost if k == 0 else 0)
        prev = (val / val.sum()).to_dict() if val.sum() > 0 else {}
    return pd.Series(out).sort_index()


def st(s):
    s = s.dropna()
    if len(s) < 6 or s.std() == 0:
        return (np.nan, np.nan, np.nan)
    eq = (1 + s).cumprod()
    return (round((eq.iloc[-1] ** (12 / len(s)) - 1) * 100, 1), round(s.mean() / s.std() * 12 ** .5, 2),
            round(((eq / eq.cummax().clip(lower=1)).min() - 1) * 100, 1))


WIN = {"2010-20": ("2010", "2020"), "2021-23": ("2021", "2023"), "IS 10-23": ("2010", "2023"), "OOS 24+": (MID, None)}
cut = lambda s, a, b: s.loc[a:b] if b else s.loc[a:]
spym = MR["SPY"].loc["2010-04":]

BASES = {"buyback cash top quintile": lambda x: x.pbq == 5, "buyback cash top 2 quintiles": lambda x: x.pbq >= 4,
         "shares shrink < -2%": lambda x: x.ns < -.02, "shares shrink < -4%": lambda x: x.ns < -.04,
         "authorization top quintile": lambda x: x.rpq == 5, "all stocks (control)": lambda x: x.ns == x.ns}


def cutq(g, f, frac, low):
    r = g.groupby("fd")[f].rank(pct=True)
    return g[(r <= frac) if low else (r > 1 - frac)]


rows, series = [], {}
for (bn, bf), vc, sc, w in itertools.product(BASES.items(), (None, .5, .33), (None, .5, .33), ("eq", "ivol")):
    g = d[bf(d)]
    if vc:
        g = cutq(g, "vol", vc, True)
    if sc:
        g = cutq(g, "size", sc, False)
    s = book_months(g, w).loc["2010-04":]
    key = (bn, f"low vol {vc}" if vc else "-", f"large {sc}" if sc else "-", w)
    series[key] = s
    row = dict(zip(("base", "vol", "size", "wt"), key), n=int(g.groupby("fd").size().median()))
    for wn, (a, b) in WIN.items():
        c_, sh, dd = st(cut(s, a, b))
        row[f"{wn} cagr"], row[f"{wn} sh"], row[f"{wn} dd"] = c_, sh, dd
        row[f"{wn} xs"] = round((cut(s, a, b) - cut(spym, a, b)).mean() * 1200, 1)
    rows.append(row)
R = pd.DataFrame(rows)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
nv = len(R[R.base != "all stocks (control)"])
print(f"variants (excluding control): {nv}")
row = {"base": "SPY"}
for wn, (a, b) in WIN.items():
    row[f"{wn} cagr"], row[f"{wn} sh"], row[f"{wn} dd"] = st(cut(spym, a, b))
print(pd.DataFrame([row]).to_string(index=False))
cols = ["base", "vol", "size", "wt", "n"] + [f"{w} {k}" for w in WIN for k in ("cagr", "sh", "dd", "xs")]
print(R.sort_values("IS 10-23 sh", ascending=False)[cols].head(30).to_string(index=False))
orig = ("buyback cash top quintile", "low vol 0.5", "large 0.5", "eq")
print("\noriginal rule (picked on 2021-23):", R.set_index(["base", "vol", "size", "wt"]).loc[orig][[c for c in cols if c not in ("base", "vol", "size", "wt")]].to_dict())
print("\ncontrol (no buyback condition), same cuts:")
print(R[R.base == "all stocks (control)"][cols].to_string(index=False))

# plateau: mean IS Sharpe of each cell's neighbours is shown by the grid; pick best IS among buyback bases
cand = R[R.base != "all stocks (control)"].sort_values("IS 10-23 sh", ascending=False)
best = tuple(cand.iloc[0][["base", "vol", "size", "wt"]])
print("\nIS pick:", best)
for key in (best, orig):
    s = series[key]
    print(f"\n== {key} ==")
    for dl in (-0.3, -1.0):
        g = d[BASES[key[0]](d)]
        if key[1] != "-":
            g = cutq(g, "vol", float(key[1].split()[-1]), True)
        if key[2] != "-":
            g = cutq(g, "size", float(key[2].split()[-1]), False)
        s2 = book_months(g, key[3], delist=dl).loc["2010-04":]
        print(f"  delisted months at {dl:+.0%}: " + " | ".join(f"{wn} {st(cut(s2, a, b))}" for wn, (a, b) in WIN.items()))
    qret = (1 + s).groupby(s.index.to_period("Q")).prod() - 1
    for wn, (a, b) in (("IS 10-23", WIN["IS 10-23"]), ("OOS 24+", WIN["OOS 24+"])):
        qq = qret[str(a):str(b)] if b else qret[str(a):]
        k5 = qq.drop(qq.nlargest(2).index)
        print(f"  {wn} quarterly: n {len(qq)}, median {qq.median():.2%}, win {(qq > 0).mean():.0%}, worst {qq.min():.1%}, best {qq.max():.1%};"
              f" Sharpe {qq.mean() / qq.std() * 2:.2f}, without best 2 quarters {k5.mean() / k5.std() * 2:.2f}")
    # name-quarter tails: drop top 5 / top 10% name-quarter returns (replaced by 0) inside the book
    g = d[BASES[key[0]](d)]
    if key[1] != "-":
        g = cutq(g, "vol", float(key[1].split()[-1]), True)
    if key[2] != "-":
        g = cutq(g, "size", float(key[2].split()[-1]), False)
    for wn, (a, b) in (("IS 10-23", WIN["IS 10-23"]), ("OOS 24+", WIN["OOS 24+"])):
        gg = g[(g.fd >= a) & ((g.fd <= f"{b}-12-31") if b else True)].dropna(subset=["r3"])
        nq = gg.groupby("fd").size()
        bq = gg.groupby("fd").r3.mean()
        x5 = gg.drop(gg.r3.nlargest(5).index)
        x10 = gg[gg.r3 < gg.r3.quantile(.9)]
        sp = lambda b_: round((b_.mean() / b_.std()) * 2, 2)
        sq = pd.Series({fd: spym.get(fd + pd.offsets.MonthEnd(3), np.nan) for fd in bq.index})
        sq = pd.Series({fd: (1 + spym.loc[fd + pd.offsets.MonthEnd(1): fd + pd.offsets.MonthEnd(3)]).prod() - 1 for fd in bq.index})
        print(f"  {wn} name-quarters {len(gg)}: book Sharpe {sp(bq)} | without top 5 {sp(x5.groupby('fd').r3.sum() / nq)} |"
              f" without top 10% {sp(x10.groupby('fd').r3.sum() / nq)} | SPY same quarters {sp(sq)} | excess/qtr median {(bq - sq).median():.2%}")
    # placebo: same cuts on random names of the same count per quarter from the whole universe
    base_n = g.groupby("fd").size()
    pool = d.copy()
    if key[1] != "-":
        pool = cutq(pool, "vol", float(key[1].split()[-1]), True)
    if key[2] != "-":
        pool = cutq(pool, "size", float(key[2].split()[-1]), False)
    pq = pool.dropna(subset=["r3"]).groupby("fd")
    real = g.dropna(subset=["r3"]).groupby("fd").r3.mean()
    for wn, (a, b) in (("IS 10-23", WIN["IS 10-23"]), ("OOS 24+", WIN["OOS 24+"])):
        fds = [f for f in real.index if f >= pd.Timestamp(a) and (b is None or f <= pd.Timestamp(f"{b}-12-31"))]
        sims = []
        for _ in range(500):
            v = pd.Series({f: pq.get_group(f).r3.sample(min(base_n.get(f, 1), len(pq.get_group(f))), random_state=rng.integers(1e9)).mean() for f in fds})
            sims.append(v.mean() / v.std() * 2)
        rv = real[fds]
        print(f"  placebo {wn}: real Sharpe {rv.mean() / rv.std() * 2:.2f}, random 50/95th pct {np.percentile(sims, 50):.2f} / {np.percentile(sims, 95):.2f}, p {(np.array(sims) >= rv.mean() / rv.std() * 2).mean():.3f}")

# sleeve on the live stack (monthly, replacement weight k picked on 2020-03..2023)
stk = pd.read_csv("_stack_equity.csv", index_col=0, parse_dates=True)["A+3D take 4x, wait"]
sm = stk.resample("ME").last().pct_change().dropna()
print(f"\n== sleeve on the live stack (monthly) ==  stack alone: all {st(sm)} IS {st(sm[:'2023'])} OOS {st(sm[MID:])}")
for key in (best, orig, ("buyback cash top quintile", "-", "-", "eq")):
    b = series[key].reindex(sm.index)
    print(f"  {key}: corr with stack {sm.corr(b):.2f}")
    for k in (.1, .2, .3):
        m = (1 - k) * sm + k * b
        print(f"    k {k}: all {st(m)} IS {st(m[:'2023'])} OOS {st(m[MID:])}")
