"""Round 10: choose WHAT each weekly slice of a cash account holds from the VIX zone (and QQQ trend).
Slices: cash, put .16/.30/.50 delta, covered call .30, QQQ shares. No margin: a new slice only uses uncommitted capital.
Real QQQ bid/ask at entry, daily marks at mid, held to expiry, $0.65/contract, 1bp on shares, T-bill interest on
cash and put collateral, dividends on shares. VIX and 200d trend are from the PREVIOUS close.
Pick on 2011-2018, judge on 2019-2025 (and the reverse). 2001-2011 uses model-priced options (Black-Scholes on VXN).
Usage: python vix_alloc.py OPT_REPO DATA_DIR OUT_PREFIX"""
import sys, json, itertools, duckdb, numpy as np, pandas as pd
from scipy.stats import norm
O, D, OUT = sys.argv[1:4]
def load(n, adj=False):
    r = json.load(open(f"{D}/{n}.json"))["chart"]["result"][0]; q = r["indicators"]
    s = pd.Series(q["adjclose"][0]["adjclose"] if adj else q["quote"][0]["close"], pd.to_datetime(np.array(r["timestamp"]) + r["meta"]["gmtoffset"], unit="s").normalize(), dtype=float).dropna(); return s[~s.index.duplicated()]
U, UA = load("QQQ"), load("QQQ", True); U = U[U.index < "2025-12-13"]; UA = UA.reindex(U.index)
VIX = load("VIX").reindex(U.index).ffill().shift(1); TR = (U > U.rolling(200).mean()).astype(float).where(U.rolling(200).mean().notna()).shift(1)
RF = load("IRX").reindex(U.index).ffill() / 25200; VXN = load("VXN").reindex(U.index).ffill() / 100
ST = ["cash", "put.16", "put.30", "put.50", "cc.30", "stock"]; FEE = .0065
def entries(ix):
    wk = ix.to_period("W"); return np.flatnonzero(np.r_[wk[:-1] != wk[1:], False])
def slots(ent, xi, n):
    z = np.zeros(len(ent)); live = []
    for j, (i, x) in enumerate(zip(ent, xi)):
        live = [(a, b) for a, b in live if a > i]; z[j] = max(0, min(1 / n, 1 - sum(b for _, b in live))); live.append((x, z[j]))
    return z
def shares(P, ent, xi, ix):
    ra = UA.reindex(ix).values; rf = RF.reindex(ix).values
    for j, (i, x) in enumerate(zip(ent, xi)):
        g = np.diff(ra[i:x+1]) / ra[i] - rf[i+1:x+1]; g[0] -= 1e-4; g[-1] -= 1e-4; P["stock"][j, i+1:x+1] = g
def real(ten):
    ix = U.index[U.index >= "2011-03-23"]; u = U.reindex(ix).values; ent = entries(ix); lo, hi = {14: (9, 18), 28: (21, 38), 45: (36, 59)}[ten]
    E_ = pd.DataFrame({"d": ix[ent], "j": np.arange(len(ent))})
    q = duckdb.sql(f"""select E_.j, c.expiration::date x, c.type tp, c.strike k, c.bid, c.ask, abs(c.delta) dl from '{O}/qqq/options_*.parquet' c join E_ on c.date::date = E_.d::date
      where c.expiration::date - c.date::date between {lo} and {hi} and c.bid > 0 and c.ask >= c.bid and abs(c.delta) between .05 and .65 and c.ask - c.bid <= greatest(.10, .15 * (c.ask + c.bid) / 2)""").df()
    q["x"] = pd.to_datetime(q.x); xi = np.minimum(ix.searchsorted(ix[ent] + pd.Timedelta(days=ten), side="right") - 1, len(ix) - 1); pk = []
    for j, g in q.groupby("j"):
        d = ix[ent[j]]; xs = [x for x in g.x.unique() if x <= ix[-1] and (g.x == x).sum() > 12]
        if not xs: continue
        x = min(xs, key=lambda x: abs((x - d).days - ten)); h = g[g.x == x]; xi[j] = ix.searchsorted(x, side="right") - 1
        for nm, tp, t in (("put.16", "put", .16), ("put.30", "put", .30), ("put.50", "put", .50), ("cc.30", "call", .30)):
            w = h[h.tp == tp]
            if len(w):
                o = w.loc[(w.dl - t).abs().idxmin()]
                if abs(o.dl - t) < .06: pk.append((j, nm, tp, x, o.k, o.bid, o.ask))
    K = pd.DataFrame(pk, columns=["j", "nm", "tp", "x", "k", "bid", "ask"]); K["d0"] = ix[ent[K.j]]
    m = duckdb.sql(f"""select K.j, K.nm, c.date::date d, (c.bid + c.ask) / 2 m from '{O}/qqq/options_*.parquet' c join K on c.expiration::date = K.x::date and c.strike = K.k and c.type = K.tp
      and c.date::date >= K.d0::date and c.date::date < K.x::date where c.ask > 0 and c.ask - c.bid <= greatest(.5, .3 * (c.ask + c.bid) / 2)""").df(); m["d"] = pd.to_datetime(m.d)
    P = {s: np.zeros((len(ent), len(ix))) for s in ST}; shares(P, ent, xi, ix); G = dict(list(m.groupby(["j", "nm"])))
    for o in K.itertuples():
        i, x = ent[o.j], xi[o.j]; 
        if x <= i: continue
        e = u[x]; g = G.get((o.j, o.nm)); mk = np.full(x - i + 1, np.nan)
        if g is not None: pos = ix.get_indexer(g.d) - i; ok = (pos >= 0) & (pos < len(mk)); mk[pos[ok]] = g.m.values[ok]
        mk[0] = (o.bid + o.ask) / 2; mk[-1] = max(o.k - e, 0) if o.tp == "put" else max(e - o.k, 0); mk = pd.Series(mk).ffill().values
        c = -np.diff(mk); c[0] -= mk[0] - o.bid + FEE
        if o.tp == "put": P[o.nm][o.j, i+1:x+1] = c / o.k
        else: P[o.nm][o.j, i+1:x+1] = P["stock"][o.j, i+1:x+1] + c / u[i]
    return ix, ent, xi, P
def model(ten, lo="2001-02-01", hi="2011-03-23"):
    ix = U.index[(U.index >= lo) & (U.index < hi)]; u, s, r = U.reindex(ix).values, VXN.reindex(ix).values, RF.reindex(ix).values * 252; ent = entries(ix)
    xi = np.minimum(ix.searchsorted(ix[ent] + pd.Timedelta(days=ten), side="right") - 1, len(ix) - 1); P = {k: np.zeros((len(ent), len(ix))) for k in ST}; shares(P, ent, xi, ix)
    def bs(S, k, t, v, r, put):
        t = np.maximum(t, 1e-9); d1 = (np.log(S / k) + (r + v * v / 2) * t) / (v * t**.5); f = -1 if put else 1
        return f * (S * norm.cdf(f * d1) - k * np.exp(-r * t) * norm.cdf(f * (d1 - v * t**.5)))
    for j, (i, x) in enumerate(zip(ent, xi)):
        if x <= i: continue
        t = (x - i - np.arange(x - i + 1)) / 252
        for nm, put, dl in (("put.16", 1, .16), ("put.30", 1, .3), ("put.50", 1, .5), ("cc.30", 0, .3)):
            d1 = norm.ppf(1 - dl) if put else norm.ppf(dl); k = u[i] * np.exp(-d1 * s[i] * t[0]**.5 + (r[i] + s[i]**2 / 2) * t[0])
            m = bs(u[i:x+1], k, t, s[i:x+1], r[i:x+1], put); c = -np.diff(m); c[0] -= .02 * m[0]
            P[nm][j, i+1:x+1] = c / k if put else P["stock"][j, i+1:x+1] + c / u[i]
    return ix, ent, xi, P
def met(X, rf):   # X: excess daily returns (n x T)
    X = np.atleast_2d(X); t = X + rf; l = np.cumsum(np.log1p(t), 1); ddn = (np.exp(l - np.maximum(np.maximum.accumulate(l, 1), 0)) - 1).min(1)
    return np.c_[100 * (np.exp(l[:, -1] * 252 / t.shape[1]) - 1), X.mean(1) / np.maximum(X.std(1), 1e-9) * 252**.5, 100 * ddn]
def zones(ix, ent):
    v, tr = VIX.reindex(ix).values[ent], TR.reindex(ix).fillna(1).values[ent]; Z = {("all",): [np.ones(len(ent), bool)]}
    for a, b in ((15, 20), (15, 25), (20, 25), (20, 30)): Z[("vix", a, b)] = [v < a, (v >= a) & (v <= b), v > b]
    for c in (20, 25, 30): Z[("trend+vix", c)] = [(tr > 0) & (v <= c), (tr > 0) & (v > c), (tr == 0) & (v <= c), (tr == 0) & (v > c)]
    Z[("trend",)] = [tr > 0, tr == 0]; return Z
B = {}
for ten in (14, 28, 45):
    n = {14: 2, 28: 4, 45: 6}[ten]
    for era, f in (("real", real), ("model", model)):
        ix, ent, xi, P = f(ten); z = slots(ent, xi, n); B[ten, era] = (ix, {k: np.stack([np.stack([(z * m) @ P[s] for s in ST]) for m in ms]) for k, ms in zones(ix, ent).items()}, (z[:, None] * P["put.30"]).any(1).sum(), len(ent))
rows = []; ser = {}
for ten in (14, 28, 45):
    ix, Zr, a, b = B[ten, "real"]; im, Zm, _, _ = B[ten, "model"]; print(f"tenor {ten}: put.30 slices {a} of {b} weeks")
    y = ix < "2019-01-01"; rf, rm = RF.reindex(ix).values, RF.reindex(im).values
    for k, A in Zr.items():
        cb = np.array(list(itertools.product(range(6), repeat=len(A))))
        for ch in np.array_split(cb, max(1, len(cb) // 300)):
            X = sum(A[g][ch[:, g]] for g in range(len(A))); Y = sum(Zm[k][g][ch[:, g]] for g in range(len(A)))
            q = np.c_[met(X[:, y], rf[y]), met(X[:, ~y], rf[~y]), met(X, rf), met(Y, rm)]
            rows += [(ten, k, "/".join(ST[c] for c in cc), *qq) for cc, qq in zip(ch, q)]
cols = [f"{m}_{p}" for p in ("tr", "te", "all", "01_11") for m in ("cagr", "sh", "dd")]
R = pd.DataFrame(rows, columns=["tenor", "rule", "holds"] + cols); R["fam"] = R.rule.map(lambda r: r[0]); R.to_pickle(OUT + ".pkl")
ix = B[28, "real"][0]; y = ix < "2019-01-01"; rf = RF.reindex(ix).values; h = UA.reindex(ix).pct_change().fillna(0).values - rf; im = B[28, "model"][0]; hm = UA.reindex(im).pct_change().fillna(0).values - RF.reindex(im).values
bh = np.r_[met(h[y], rf[y])[0], met(h[~y], rf[~y])[0], met(h, rf)[0], met(hm, RF.reindex(im).values)[0]]
pd.set_option("display.width", 250, "display.max_colwidth", 48, "display.max_columns", 30)
print("cols: tr=2011-18 te=2019-25 01_11=modelled options\nBUY&HOLD QQQ", dict(zip(cols, bh.round(2))))
print("\nNO VIX, always one thing"); print(R[(R.fam == "all") & (R.tenor == 28)].drop(columns=["fam", "rule"]).round(2).to_string())
for lab, a, b in (("picked on 2011-18", "tr", "te"), ("picked on 2019-25", "te", "tr")):
    print("\n=====", lab)
    for f, G in R.groupby("fam"): print(f, len(G), "rank corr of Sharpe between halves %.2f" % G[f"sh_{a}"].corr(G[f"sh_{b}"], method="spearman"), "| beat QQQ Sharpe in pick half %d, of those also in other half %d" % ((G[f"sh_{a}"] > bh[cols.index(f'sh_{a}')]).sum(), ((G[f"sh_{a}"] > bh[cols.index(f'sh_{a}')]) & (G[f"sh_{b}"] > bh[cols.index(f'sh_{b}')])).sum()))
    print("top 8 by Sharpe with CAGR >= 10% in pick half"); print(R[R[f"cagr_{a}"] >= 10].sort_values(f"sh_{a}", ascending=False).drop(columns="fam").head(8).round(2).to_string())
    print("top 8 by CAGR"); print(R.sort_values(f"cagr_{a}", ascending=False).drop(columns="fam").head(8).round(2).to_string())
    for f in ("vix", "trend", "trend+vix"): print("best Sharpe,", f); print(R[(R.fam == f) & (R[f"cagr_{a}"] >= 10)].sort_values(f"sh_{a}", ascending=False).head(2).drop(columns="fam").round(2).to_string(header=False))
