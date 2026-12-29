"""Round 11. A: scale Nasdaq exposure by target/VIX (weekly, previous close), 1990-2026; >1x is a slice in a 3x fund.
Pick on 1990-2008, judge on 2009-2026. B: same idea on real QQQ quotes 2011-2025, spare cash sells .30 puts.
Costs: 2bp of turnover, 3x fund 0.95%/yr + financing at T-bill+0.4%. Usage: python vix_sizing.py OPT_REPO DATA_DIR ALLOC_PREFIX"""
import sys, pathlib, numpy as np, pandas as pd
src = (pathlib.Path(__file__).parent / "vix_alloc.py").read_text(); exec(compile(src.split("B = {}")[0], "alloc", "exec"))
END = "2026-12-28"; q = load("NDX"); q = q[(q.index >= "1990") & (q.index < END)]; ix = q.index; v = load("VIX").reindex(ix).ffill(); rf = load("IRX").reindex(ix).ffill().bfill() / 25200
r = q.pct_change().fillna(0) + .007 / 252; x = (r - rf).values; rv = np.log(q).diff().rolling(20).std() * 252**.5 * 100; tr = (q > q.rolling(200).mean()) | q.rolling(200).mean().isna()
wk = ix.to_period("W"); last = np.r_[wk[:-1] != wk[1:], True]
def run(w):
    w = w.where(last).ffill().shift(1).fillna(0).values; lev = np.maximum(w - 1, 0)            # set at weekly close, earns from next day
    return w * x - np.abs(np.diff(w, prepend=0)) * 2e-4 - lev / 2 * (3 * .0095 / 3 + 2 * .004) / 252, w
eras = {"tr90_08": ix < "2009", "te09_26": ix >= "2009", "te19_26": ix >= "2019", "all": np.ones(len(ix), bool)}; rows = []
def add(n, w):
    e, w_ = run(w); d = dict(rule=n, avg_expo=w_.mean())
    for k, m in eras.items(): c = met(e[m], rf.values[m])[0]; d |= {f"cagr_{k}": c[0], f"sh_{k}": c[1], f"dd_{k}": c[2]}
    rows.append(d); return e
one = pd.Series(1., ix); keep = {"hold": add("HOLD Nasdaq", one)}
for cap in (1, 1.5, 2):
    for t in (15, 20, 25, 30):
        for nm, s in (("VIX", v), ("realized", rv.bfill())):
            for tn, g in (("", one), ("+200d", tr.astype(float))): keep[(cap, t, nm, tn)] = add(f"min({cap}, {t}/{nm}){tn}", (t / s).clip(upper=cap) * g)
add("200d trend only", tr.astype(float)); S = pd.DataFrame(rows); pd.set_option("display.width", 250, "display.max_columns", 30); S.to_csv(sys.argv[3] + "_sizing.csv", index=False)
s = S[1:-1]; hb = S.iloc[0]
b = s.sort_values("sh_tr90_08").iloc[-1]; print("\nPICKED on 1990-2008 by Sharpe:\n", {k: round(z, 2) if not isinstance(z, str) else z for k, z in b.items()}); print("hold:", {k: round(z, 2) if not isinstance(z, str) else z for k, z in hb.items()})
print("rank corr train/test %.2f; rules beating hold's Sharpe in 1990-2008: %d of %d, in 2009-26: %d, both: %d" % (s.sh_tr90_08.corr(s.sh_te09_26, method="spearman"), (s.sh_tr90_08 > hb.sh_tr90_08).sum(), len(s), (s.sh_te09_26 > hb.sh_te09_26).sum(), ((s.sh_tr90_08 > hb.sh_tr90_08) & (s.sh_te09_26 > hb.sh_te09_26)).sum()))
def boot(a, b_, m, n=2000, L=60):
    rng = np.random.default_rng(0); a, b_ = a[m], b_[m]; T = len(a); f = lambda z: z.mean(-1) / z.std(-1) * 252**.5; out = []
    for _ in range(n // 200): i = (rng.integers(0, T, (200, T // L + 1))[..., None] + np.arange(L)).reshape(200, -1)[:, :T] % T; out.append(f(a[i]) - f(b_[i]))
    o = np.concatenate(out); return np.percentile(o, [5, 50, 95]).round(2), (o <= 0).mean()
for k in [(1, 20, "VIX", ""), (1.5, 25, "VIX", ""), (1.5, 25, "VIX", "+200d"), (2, 30, "VIX", "+200d"), (1, 20, "VIX", "+200d"), (1, 30, "realized", "+200d"), (1, 20, "realized", ""), (1.5, 20, "realized", ""), (1.5, 25, "realized", "")]:
    print(k, "Sharpe gain over hold, 5/50/95%:", *[f"{e}: {boot(keep[k], keep['hold'], m)}" for e, m in eras.items() if e != "te19_26"])
print("\nB. real QQQ quotes 2011-2025, 28-day slices")
jx, ent, xi, P = real(28); z = slots(ent, xi, 4); R0 = RF.reindex(jx).values; V = VIX.reindex(jx).values[ent]; T_ = TR.reindex(jx).values[ent]; y = jx < "2019"
h = UA.reindex(jx).pct_change().fillna(0).values - R0
def show(n, e): print(f"  {n:52}", " | ".join("%5.1f %5.2f %5.0f" % tuple(met(e[m], R0[m])[0]) for m in (y, ~y, np.ones(len(jx), bool))))
print("  cagr/sharpe/worst drop: 2011-18 | 2019-25 | all"); show("HOLD QQQ", h)
for t in (15, 20, 25):
    w = np.minimum(1, t / V)
    show(f"QQQ min(1,{t}/VIX), rest cash", (z * w) @ P["stock"]); show(f"QQQ min(1,{t}/VIX), rest sells .30 puts", (z * w) @ P["stock"] + (z * (1 - w)) @ P["put.30"])
    show(f"QQQ constant {w.mean():.2f}, rest cash", (z * w.mean()) @ P["stock"])
    show(f"QQQ constant {w.mean():.2f}, rest sells .30 puts", (z * w.mean()) @ P["stock"] + (z * (1 - w.mean())) @ P["put.30"])
RV = (np.log(U).diff().rolling(20).std() * 252**.5 * 100).shift(1).reindex(jx).values[ent]
for t in (15, 20, 25):
    w = np.minimum(1, t / RV); show(f"QQQ min(1,{t}/realized), rest cash", (z * w) @ P["stock"]); show(f"QQQ min(1,{t}/realized), rest sells .30 puts", (z * w) @ P["stock"] + (z * (1 - w)) @ P["put.30"]); show(f"QQQ constant {w.mean():.2f}, rest sells .30 puts", (z * w.mean()) @ P["stock"] + (z * (1 - w.mean())) @ P["put.30"])
hv = V > 25; show("puts half size, full >25 (last lead)", (z * (.5 + .5 * hv)) @ P["put.30"]); show("puts always full", z @ P["put.30"])
show("QQQ <=25, puts >25", (z * ~hv) @ P["stock"] + (z * hv) @ P["put.30"]); show("half QQQ always, other half puts only >25", .5 * (z @ P["stock"]) + .5 * ((z * hv) @ P["put.30"]))
A = pd.read_pickle(sys.argv[3] + ".pkl"); G = A[(A.fam == "vix") & (A.sh_tr > .89) & (A.sh_te > .86)]; print("\nVIX-zone rules beating QQQ Sharpe in both halves:", len(G)); print(G.sort_values("sh_all", ascending=False).drop(columns="fam").head(12).round(2).to_string())

print("\nC. realized-vol sizing, checks (cagr/sharpe/drop: 1990-08 | 2009-26 | 2019-26)")
def line(n, w): e, a = run(w); print(f"  {n:46} avg {a.mean():.2f} | " + " | ".join("%5.1f %5.2f %5.0f" % tuple(met(e[eras[k]], rf.values[eras[k]])[0]) for k in ("tr90_08", "te09_26", "te19_26")))
line("hold", one)
for n in (10, 20, 40, 60):
    for t in (20, 25):
        s_ = (np.log(q).diff().rolling(n).std() * 252**.5 * 100).bfill(); line(f"min(1.5, {t}/{n}d realized)", (t / s_).clip(upper=1.5))
line("min(1.5, 20/20d) one week late", (20 / rv.bfill()).clip(upper=1.5).shift(5).bfill()); w0 = (20 / rv.bfill()).clip(upper=1.5); line("constant at its average size", one * run(w0)[1].mean())
line("min(1.5, 20/max(VIX, realized))", (20 / np.maximum(v, rv.bfill())).clip(upper=1.5)); line("min(1.5, 20/min(VIX, realized))", (20 / np.minimum(v, rv.bfill())).clip(upper=1.5))
e, a = run(w0); print("latest", ix[-1].date(), "realized %.1f VIX %.1f -> size %.2f; turnover/yr %.1f" % (rv.iloc[-1], v.iloc[-1], min(1.5, 20 / rv.iloc[-1]), np.abs(np.diff(a)).sum() / (len(a) / 252)))
yy = pd.DataFrame({"rule": e + rf.values, "hold": x + rf.values}, ix).groupby(ix.year).apply(lambda d: (1 + d).prod() - 1) * 100; print(yy.round(0).T.to_string())
for px in ("GSPC", "RUT"):
    p = load(px).reindex(ix).ffill(); x = (p.pct_change().fillna(0) - rf).values + .015 / 252; s_ = (np.log(p).diff().rolling(20).std() * 252**.5 * 100).bfill(); print(px); line("hold", one); line("min(1.5, 15/20d realized)", (15 / s_).clip(upper=1.5)); line("min(1.5, 15/VIX)", (15 / v).clip(upper=1.5))
