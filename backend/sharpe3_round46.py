"""Sharpe-3 round 46: variance-swap-replicated variance risk premium as a size gate (backlog 5). Model-free 30d implied variance of QQQ from the
cached 15:50 chains (engine/.cache/chain_1550/QQQ/days, CBOE VIX method, r = 0): forward from put-call parity at the strike with the smallest |C - P|,
OTM mids with bid > 0, two expirations bracketing 30 calendar days (near >= 7 DTE), linear in total variance. Premium = implied vol - trailing 21d
realized (and minus round 39's GARCH forecast). Gate = halve the turbulence-gated four-signal portfolio when the premium (prior day) is in its
trailing bottom/top decile (252d, min 126), as round 39; + .5 earnings yield."""
import glob
exec(open("sharpe3_round39.py").read().split("prem = {")[0])
P = "/app/engine/.cache/chain_1550/QQQ/days/"


def var30(d):
    d = d[(d.bid > 0) & (d.ask >= d.bid)].assign(mid=lambda x: (x.bid + x.ask) / 2)
    T = ((d.expiration - d.date).dt.days + 8 / 24 / 60 * 0) / 365
    d = d.assign(T=T)
    ex = sorted(d[d["T"] * 365 >= 7].expiration.unique())
    near = [e for e in ex if (e - d.date.iloc[0]).days <= 30]
    far = [e for e in ex if (e - d.date.iloc[0]).days > 30]
    if not near or not far:
        return np.nan
    out = []
    for e in (near[-1], far[0]):
        x = d[d.expiration == e].pivot_table(index="strike", columns="right", values="mid")
        if not {"C", "P"} <= set(x) or len(x) < 10:
            return np.nan
        t = (e - d.date.iloc[0]).days / 365
        cp = (x.C - x.P).dropna()
        k = cp.abs().idxmin()
        F = k + cp[k]
        K0 = max([s for s in x.index if s <= F], default=x.index[0])
        q = pd.concat([x.P[x.index < K0], pd.Series({K0: x.loc[K0, ["C", "P"]].mean()}), x.C[x.index > K0]]).dropna().sort_index()
        dk = pd.Series(np.gradient(q.index.values), q.index)
        out.append((t, (2 / t) * (dk / q.index.values ** 2 * q).sum() - (F / K0 - 1) ** 2 / t))
    (t1, v1), (t2, v2) = out
    w = (t2 - 30 / 365) / (t2 - t1)
    return (w * t1 * v1 + (1 - w) * t2 * v2) * 365 / 30


iv = {}
for f in sorted(glob.glob(P + "*.parquet")):
    d = pd.read_parquet(f)
    if len(d):
        iv[d.date.iloc[0]] = var30(d)
iv = np.sqrt(pd.Series(iv).dropna().clip(lower=0))
iv.index = pd.to_datetime(iv.index).normalize()
vx = vxn.reindex(iv.index)
print(f"replicated 30d QQQ implied vol: days {len(iv)}, median {iv.median():.3f}; corr with VXN {iv.corr(vx):.3f}, median gap to VXN {(iv - vx).median():+.4f}")
prem = {"swap - realized": (iv - rv).dropna(), "swap - GARCH": (iv - f21).dropna()}
rows = [("turbulence (reference)", g)]
for name, s in prem.items():
    s1 = s.shift(1).reindex(p4.index)
    lo, hi = (s.rolling(252, min_periods=126).quantile(c).shift(1).reindex(p4.index) for c in (.1, .9))
    for tail, m in (("bottom", s1 < lo), ("top", s1 > hi)):
        print(f"{name:16} {tail:6} decile days IS {m[I].sum():3} OOS {m[O].sum():3}: p4 inside IS {sr(p4[I][m[I]]):5.2f} OOS {sr(p4[O][m[O]]):5.2f} | outside IS {sr(p4[I][~m[I]]):.2f} OOS {sr(p4[O][~m[O]]):.2f}")
        rows += [(f"{name} {tail} x.5", g.where(~m, g * .5)), (f"{name} {tail} x1.5", g.where(~m, g * 1.5))]
for name, x in rows:
    b = x + .5 * z
    print(f"{name:30} + .5 EY IS {sr(b[I]):.2f} OOS {sr(b[O]):.2f} no-10-best {nb(b[O]):.2f}")
