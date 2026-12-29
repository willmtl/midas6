"""Does the VIX complex improve WHEN / HOW MUCH to sell cash-secured QQQ puts?
Weekly ladder: each week's last close, sell a ~28-day 0.30-delta QQQ put on 1/4 of capital, hold to expiry.
Puts are MODEL-priced (Black-Scholes, sigma = IVM x VXN), not real fills. Daily marks. Cash earns 13-wk T-bill.
Signals use only data known at the entry close. Placebo: circularly shift each signal in time (same
exposure and clustering, wrong dates) and ask how often a shifted one does at least as well.
Usage: python vix_put_timing.py DATA_DIR OUT_CSV      (DATA_DIR holds Yahoo v8 chart JSONs)"""
import sys, json, numpy as np, pandas as pd
from scipy.stats import norm
D, OUT = sys.argv[1], sys.argv[2]
def load(n, adj=False):
    r = json.load(open(f"{D}/{n}.json"))["chart"]["result"][0]
    ix = pd.to_datetime(np.array(r["timestamp"]) + r["meta"]["gmtoffset"], unit="s").normalize()
    q = r["indicators"]
    s = pd.Series(q["adjclose"][0]["adjclose"] if adj else q["quote"][0]["close"], ix, dtype=float).dropna()
    return s[~s.index.duplicated()]
qqq = load("QQQ"); df = pd.DataFrame({"q": qqq, "qa": load("QQQ", True)})
for k in ["VIX", "VIX3M", "VIX9D", "VVIX", "VXN", "IRX"]: df[k] = load(k).reindex(df.index).ffill(limit=3)
df = df[df.index < "2026-12-28"]                       # drop today's unfinished bar
rv = np.log(df.q).diff().rolling(20).std() * 252**.5 * 100
v = df.VIX; ts = v / df.VIX3M
rank1y = v.rolling(252).rank(pct=True)
vv80 = df.VVIX.expanding(252).quantile(.8)
back = ts > 1
m20 = v.rolling(20).mean(); hi10 = v.rolling(10).max()
spiked = (v > 1.3 * m20).rolling(10).max() == 1
vrp = df.VXN - rv
b = lambda c, *need: c.astype(float).where(pd.concat(need, axis=1).notna().all(axis=1))
regime = np.select([(v > 20) & (v < .88 * hi10), (v > 1.1 * m20) & (v > 15), v < 16], ["peaking", "spiking", "calm"], "elevated")
regime = pd.Series(regime, df.index)
S = {
 "OLD skip calm VIX (<16)":            b(v >= 16, v),
 "OLD skip spiking regime":            b(regime != "spiking", m20),
 "OLD size by VIX/18":                 (v / 18).clip(.7, 1.8) / 1.8,
 "1 sell only if VIX<VIX3M":           b(ts < 1, ts),
 "2 half size, full 10d after backwardation ends": b(~back & (back.rolling(10).max() == 1), ts) * .5 + .5,
 "3 sell only if VIX9D<VIX":           b(df.VIX9D < v, df.VIX9D),
 "4 sell only if VXN>realized vol":    b(vrp > 0, vrp),
 "5 skip if VVIX in its top 20%":      b(df.VVIX <= vv80, vv80),
 "6 half size, full once a VIX spike fades 15%": b(spiked & (v < .85 * hi10), m20) * .5 + .5,
 "7 skip if QQQ and VIX both up on week": b(~((df.q.pct_change(5) > 0) & (v.pct_change(5) > 0)), v.shift(5)),
 "8 skip if VIX in bottom 20% of its year": b(rank1y > .2, rank1y),
}
def put(s, k, t, sig, r):
    t = np.maximum(t, 1e-9); d1 = (np.log(s / k) + (r + sig**2 / 2) * t) / (sig * t**.5)
    return k * np.exp(-r * t) * norm.cdf(-(d1 - sig * t**.5)) - s * norm.cdf(-d1)
def ladder(d, delta=.30, H=20, fr=.02, ivm=1.0):
    """rows = entry weeks, cols = days; daily P&L per $ of strike collateral."""
    q, sig, r = d.q.values, d.VXN.values / 100 * ivm, d.IRX.values / 100
    wk = d.index.to_period("W"); ent = [i for i in range(len(d) - H - 1) if wk[i] != wk[i + 1]]
    M = np.zeros((len(ent), len(d)))
    for j, i in enumerate(ent):
        T = H / 252; k = q[i] * np.exp(-norm.ppf(1 - delta) * sig[i] * T**.5 + (r[i] + sig[i]**2 / 2) * T)
        p = put(q[i:i+H+1], k, (H - np.arange(H + 1)) / 252, sig[i:i+H+1], r[i:i+H+1])
        p[-1] = max(k - q[i + H], 0)
        g = -np.diff(p); g[0] -= fr * p[0]
        M[j, i+1:i+H+1] = g / k
    return np.array(ent), M
def stats(x, rf):
    eq = np.cumprod(1 + x + rf); y = len(x) / 252
    return [100 * (eq[-1]**(1 / y) - 1), x.mean() / x.std() * 252**.5, 100 * (eq / np.maximum.accumulate(eq) - 1).min()]
rng = np.random.default_rng(0)
def run(name, sig, start=None, end=None, lag=0, nperm=2000, **kw):
    s = sig.shift(lag); d = df.assign(s=s).dropna(subset=["s", "VXN", "IRX"])
    d = d[(d.index >= (start or "1990")) & (d.index < (end or "2100"))]
    ent, M = ladder(d, **kw); w = d.s.values[ent]; rf = d.IRX.values / 100 / 252
    x = w @ M / 4; base = np.ones(len(w)) @ M / 4; sh = lambda z: z.mean(-1) / z.std(-1) * 252**.5
    off = rng.integers(8, len(w) - 8, nperm) if nperm else []
    pl = np.array([sh(np.roll(w, o) @ M / 4) for o in off])
    a, c, m = stats(x, rf), stats(base, rf), stats(base * w.mean(), rf)
    tr = M.sum(1) * 100; on = w > np.median(w) if w.max() > w.min() and np.median(w) < w.max() else w >= w.max()
    return dict(signal=name, start=str(d.index[0].date()), weeks=len(w), exposure=w.mean(), cagr=a[0], sharpe=a[1], maxdd=a[2],
      always_cagr=c[0], always_sharpe=c[1], always_dd=c[2], matched_cagr=m[0], matched_dd=m[2],
      placebo_p=(1 + (pl >= a[1]).sum()) / (1 + len(pl)) if len(pl) else np.nan,
      put_ret_on=tr[on].mean(), put_ret_off=tr[~on].mean() if (~on).any() else np.nan, n_on=on.sum())
pd.set_option("display.width", 250, "display.max_columns", 30, "display.max_colwidth", 46)
R = pd.DataFrame([run(k, s) for k, s in S.items()]); R.to_csv(OUT, index=False)
print(R.round(3).to_string())
print("\nROBUSTNESS sharpe gain over always-sell (strategy minus always)")
var = {"pre2017": dict(end="2017"), "2017on": dict(start="2017"), "ex2020": None, "lag1": dict(lag=1), "iv x0.9": dict(ivm=.9),
       "iv x1.1": dict(ivm=1.1), "d.16": dict(delta=.16), "d.50": dict(delta=.5), "fr5%": dict(fr=.05), "10day": dict(H=10)}
T = {}
for k, s in S.items():
    T[k] = {}
    for n, kw in var.items():
        if kw is None: continue
        z = run(k, s, nperm=0, **kw); T[k][n] = z["sharpe"] - z["always_sharpe"]
T = pd.DataFrame(T).T; print(T.round(2).to_string()); T.to_csv(OUT.replace(".csv", "_robustness.csv"))
last = df.iloc[-1]; print("\nLATEST", df.index[-1].date(), last.round(2).to_dict(), "ts", round(ts.iloc[-1], 3), "rv20", round(rv.iloc[-1], 1), "rank1y", round(rank1y.iloc[-1], 2), regime.iloc[-1])
for k, s in S.items(): print("  now", k, round(float(s.iloc[-1]), 2))
