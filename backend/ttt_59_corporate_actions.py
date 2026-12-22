"""Item 59, corporate-action invariance. Do economically equivalent price representations give the same research answer?
Universe: PIT top 500 (delisted kept), month-end closes 2017-01..2026-11. Four representations of the same prices:
  A  DB closes (split-adjusted, what the research uses)
  B  Polygon grouped raw closes (adjusted=false) re-adjusted here with the Polygon split list: divide by the product of
     split_to/split_from for every split executed after the date (independent rebuild of A)
  C  raw closes, not adjusted (the wrong representation: a split shows as a crash)
  D  A times a random per-ticker constant (share-count rescaling; return signals must be unchanged)
Signals at month end t, each from its own representation: mom = close(t-1)/close(t-12) - 1, rev = close(t)/close(t-1) - 1,
high = close(t) / max(close t-12..t) (month-end proxy of 52-week-high proximity); outcome = next month return computed
from the same representation (so C's fake crashes enter both signal and outcome). Book = top quintile - bottom quintile,
equal weight. Also: the $5 price filter (price-level rules need the price actually traded, i.e. raw, not adjusted), and a
daily audit of DB closes on split execution dates (an unadjusted split leaves a jump of about the split ratio).
IS 2020-23, OOS 2024+; last full month Nov 2026."""
import glob, os, numpy as np, pandas as pd, ttt_common as C

P = C.panel()
END = "2026-11-30"
cl, live = P["close"], P["live"]
me = pd.DatetimeIndex(C.month_ends(P, "2017-01-01")); me = me[me <= END]
grp = {}
for d in me:
    f = f"/app/engine/.cache/grouped/{d:%Y-%m-%d}.parquet"
    if os.path.exists(f):
        g = pd.read_parquet(f); grp[d] = g.set_index("ticker").close
raw = pd.DataFrame(grp).T.reindex(me)
tick = [t for t in cl.columns if t in raw.columns]
print(f"month ends {len(me)}, with grouped file {len(grp)}; panel names {cl.shape[1]}, also in grouped {len(tick)}")

def split_list(t):
    f = sorted(glob.glob(f"/app/engine/.cache/splits/{t}_*.parquet"))
    return pd.read_parquet(f[-1]) if f else None
fac = pd.DataFrame(1.0, me, tick); nsplit, nolist = 0, 0
for t in tick:
    s = split_list(t)
    if s is None:
        nolist += 1; continue
    for x in s.dropna().itertuples():
        r = float(x.split_to) / float(x.split_from)
        if r > 0 and r != 1:
            fac.loc[fac.index < pd.Timestamp(x.execution_date), t] *= r; nsplit += 1
A = cl.reindex(me)[tick].where(live.reindex(me)[tick])
Craw = raw[tick].where(A.notna())
B = Craw / fac
rng = np.random.default_rng(59)
Dm = A * pd.Series(10 ** rng.uniform(-2, 2, len(tick)), tick)
reps = {"A DB adjusted": A, "B raw re-adjusted": B, "C raw unadjusted": Craw, "D A x constant": Dm}

def book(X):
    mom = X.shift(1) / X.shift(12) - 1; rev = X / X.shift(1) - 1; high = X / X.rolling(13, min_periods=13).max()
    fwd = X.shift(-1) / X - 1
    out = {}
    for name, s in (("mom", mom), ("rev", rev), ("high", high)):
        r = []
        for d in me[:-1]:
            v = pd.DataFrame({"s": s.loc[d], "y": fwd.loc[d]}).dropna()
            if len(v) < 100:
                r.append(np.nan); continue
            q = pd.qcut(v.s.rank(method="first"), 5, labels=False)
            r.append((v.y[q == 4].mean() - v.y[q == 0].mean()) * 100)
        out[name] = pd.Series(r, me[:-1])
    return pd.DataFrame(out), {"mom": mom, "rev": rev, "high": high}

res, sig = {}, {}
for k, X in reps.items():
    res[k], sig[k] = book(X)
rows, mt = [], []
for k, R in res.items():
    for s in R.columns:
        x = R[s].dropna(); x = x[x.index >= C.IS[0]]
        i, o = x[:C.IS[1]], x[C.OOS[0]:]
        rows.append(dict(rep=k, signal=s, m_is=i.mean(), t_is=C.tstat(i), m_oos=o.mean(), t_oos=C.tstat(o), n=len(x),
                         omega=x[x > 0].sum() / -x[x < 0].sum(), sharpe=x.mean() / x.std() * 12 ** .5, p95=x.quantile(.95), p5=x.quantile(.05)))
        if k != "A DB adjusted":
            d = (x - res["A DB adjusted"][s].reindex(x.index)).dropna()
            ic = [sig[k][s].loc[t].rank().corr(sig["A DB adjusted"][s].loc[t].rank()) for t in x.index]
            mt.append(dict(rep=k, signal=s, mean_abs_diff_pp=d.abs().mean(), max_abs_diff_pp=d.abs().max(),
                           months_diff_gt_1pp=int((d.abs() > 1).sum()), rank_corr_vs_A_median=np.nanmedian(ic), rank_corr_min=np.nanmin(ic)))
T = pd.DataFrame(rows).round(3); MT = pd.DataFrame(mt).round(3)

# $5 filter: adjusted vs traded price
p5 = pd.DataFrame({"A": (A < 5).sum(1), "raw": (Craw < 5).sum(1), "disagree": ((A < 5) != (Craw < 5)).where(A.notna() & Craw.notna()).sum(1)})
p5 = p5[p5.index >= C.IS[0]]
# daily audit of DB closes on split execution dates
aud = []
idx = cl.index
for t in tick:
    s = split_list(t)
    if s is None:
        continue
    for x in s.dropna().itertuples():
        d = pd.Timestamp(x.execution_date); r = float(x.split_to) / float(x.split_from)
        if not ("2017-01-01" <= str(d.date()) <= END) or r == 1 or d not in idx:
            continue
        j = idx.get_loc(d)
        a0, a1 = cl[t].iloc[j - 1], cl[t].iloc[j]
        if not (np.isfinite(a0) and np.isfinite(a1)):
            continue
        ra = a1 / a0
        aud.append(dict(t=t, d=d.date(), ratio=r, db_ret=ra - 1, unadjusted=abs(np.log(ra * r)) < .15 and abs(np.log(r)) > .15))
AU = pd.DataFrame(aud)
bad = AU[AU.unadjusted] if len(AU) else AU
body = (f"Month ends {len(me)} ({len(grp)} with a grouped raw file); names in both panel and raw {len(tick)}; Polygon splits applied {nsplit}; "
        f"names with no cached split list {nolist}.\n\n## Q5-Q1 books by representation (% per month)\n\n```\n" + T.to_string() +
        "\n```\n\n## Difference vs A (pp per month) and signal rank correlation\n\n```\n" + MT.to_string() +
        "\n```\n\n## $5 filter: names below $5 (A adjusted vs raw traded price), month ends 2020+\n\n" +
        f"mean per month: A {p5.A.mean():.1f}, raw {p5.raw.mean():.1f}, classified differently {p5.disagree.mean():.1f} "
        f"(max {int(p5.disagree.max())}).\n\n## DB split audit (daily, split execution dates 2017+)\n\n"
        f"split dates checked {len(AU)}, DB close looks unadjusted (jump ~ split ratio) {len(bad)}.\n\n```\n" +
        (bad.head(20).to_string() if len(bad) else "none") + "\n```\n")
C.write("ttt_59_corporate_actions", __doc__, body)
