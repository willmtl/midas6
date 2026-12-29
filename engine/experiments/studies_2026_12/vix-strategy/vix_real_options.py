"""Round 8: REAL end-of-day QQQ/SPY quotes. Every week (last session) open a ~28-day position, hold to expiry.
Sell at bid, buy at ask, $0.65/contract. Signals use the PREVIOUS day's VIX close, so no look-ahead.
Returns are % of strike (puts) or of share price (stock, covered call, long call). No interest on cash, no dividends.
Usage: python vix_real_options.py OPT_REPO DATA_DIR OUT_CSV TICKER"""
import sys, json, duckdb, numpy as np, pandas as pd
O, D, OUT, T = sys.argv[1:5]
def load(n):
    r = json.load(open(f"{D}/{n}.json"))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(np.array(r["timestamp"]) + r["meta"]["gmtoffset"], unit="s").normalize(), dtype=float).dropna(); return s[~s.index.duplicated()]
v = load("VIX"); m20, hi10 = v.rolling(20).mean(), v.rolling(10).max(); v3 = load("VIX3M").reindex(v.index)
F = pd.DataFrame({"vix": v, "brake": ((v > 1.1 * m20) & (v > 15) & ~((v > 20) & (v < .88 * hi10))).astype(float), "ts": v / v3}).shift(1)
u = load(T); u = u[(u.index >= "2008") & (u.index < "2025-12-13")]
wk = u.index.to_period("W"); ent = u.index[np.r_[wk[:-1] != wk[1:], False]]
E_ = pd.DataFrame({"d": ent})
q = duckdb.sql(f"""select c.date::date d, c.expiration::date x, c.type tp, c.strike k, c.bid, c.ask, abs(c.delta) dl, c.implied_volatility iv
  from '{O}/{T.lower()}/options_*.parquet' c join E_ on c.date::date = E_.d::date
  where c.expiration::date - c.date::date between 21 and 38 and c.bid > 0 and c.ask >= c.bid and abs(c.delta) between .05 and .85""").df()
q["d"] = pd.to_datetime(q.d); q["x"] = pd.to_datetime(q.x); FEE = .0065
q = q[(q.ask - q.bid) <= np.maximum(.10, .15 * (q.ask + q.bid) / 2)]; rows = []
for d, g in q.groupby("d"):
    s = u[d]; xs = [x for x in sorted(g.x.unique(), key=lambda x: abs((x - d).days - 28)) if x <= u.index[-1] and (g.x == x).sum() > 15]
    if not xs: continue
    x = xs[0]; e = u.asof(x); h = g[g.x == x]; r = dict(d=d, x=x, stock=100 * (e / s - 1))
    def pick(tp, t):
        z = h[h.tp == tp]
        if z.empty: return None
        o = z.loc[(z.dl - t).abs().idxmin()]; return o if abs(o.dl - t) < .06 else None
    for t in (.16, .30, .50):
        o = pick("put", t)
        if o is not None: r[f"put{t:.2f}"] = 100 * (o.bid - FEE - max(o.k - e, 0)) / o.k; r[f"iv{t:.2f}"] = o.iv * 100
    c, a = pick("call", .30), pick("call", .50)
    if c is not None: r["cc.30"] = 100 * (e - s + c.bid - FEE - max(e - c.k, 0)) / s
    if a is not None: r["longcall.50"] = 100 * (max(e - a.k, 0) - a.ask - FEE) / s
    rows.append(r)
R = pd.DataFrame(rows).merge(F, left_on="d", right_index=True, how="left"); R.to_csv(OUT, index=False)
cols = ["put0.16", "put0.30", "put0.50", "cc.30", "stock", "longcall.50"]; rng = np.random.default_rng(0)
print(f"\n##### {T}: {len(R)} weekly entries {R.d.min().date()}..{R.d.max().date()}; missing {R[cols].isna().sum().to_dict()}")
R["bucket"] = pd.cut(R.vix, [0, 15, 20, 25, 30, 100], right=False)
print(R.groupby("bucket", observed=True)[cols].mean().round(2).assign(n=R.groupby("bucket", observed=True).size()).to_string())
print("win% puts .30", (R.groupby("bucket", observed=True)["put0.30"].apply(lambda s: (s > 0).mean() * 100)).round(0).to_dict())
def shift_p(y, w):
    k = y.notna() & w.notna(); y, w = y[k].values, w[k].values.astype(float); f = lambda w: y[w > 0].mean() - y.mean(); o = f(w); T_ = len(w)
    return o, np.mean([f(np.roll(w, i)) >= o for i in range(8, T_ - 8)])
for nm, w in {"VIX>30": R.vix > 30, "VIX>25": R.vix > 25, "VIX<15": R.vix < 15, "brake ON": R.brake > 0, "VIX>VIX3M": R.ts > 1}.items():
    print(nm, "n", int(w.sum()), {c: "%+.2f p%.2f" % shift_p(R[c], w) for c in cols}, "stock-put.30 %+.2f p%.2f" % shift_p(R.stock - R["put0.30"], w), "stock-cc %+.2f p%.2f" % shift_p(R.stock - R["cc.30"], w))
# weekly ladder: each expiry's P&L booked at expiry on 1/4 of capital
def eq(y, w):
    p = (y * w / 400).groupby(R.x).sum(); e = (1 + p).cumprod(); yrs = (R.x.max() - R.d.min()).days / 365.25
    return f"cagr {100 * (e.iloc[-1]**(1 / yrs) - 1):.1f} dd {100 * (e / e.cummax().clip(lower=1) - 1).min():.0f} worst4wk {100 * p.rolling(4).sum().min():.0f}"
one = pd.Series(1., R.index); br = 1 - R.brake.fillna(0); hv = (R.vix > 30); P = R["put0.30"].fillna(0)
for n, y, w in [("always put.30", P, one), ("same exposure as brake", P, one * br.mean()), ("put.30 with brake", P, br), ("always stock", R.stock, one), ("always cc", R["cc.30"].fillna(0), one),
  ("put.30, own stock instead when VIX>30", P.where(~hv, R.stock), one), ("cc, own stock instead when VIX>30", R["cc.30"].fillna(0).where(~hv, R.stock), one),
  ("put.30, own stock when VIX<20", P.where(R.vix >= 20, R.stock), one)]: print(f"  {n:40}", eq(y, w))
