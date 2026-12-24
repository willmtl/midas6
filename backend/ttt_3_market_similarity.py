"""Item 3, historical market similarity (analog sessions). Daily market state at the close of d, 12 features: VIX level and
20-session change, BAA-10y credit spread level and 20-session change, 10y-3m curve (FRED, lagged one session: published
the next morning), IEF 60-session return (rates), SPY 20/60-session return, SPY vs its 200-session average, SPY 20-session
realized vol, RSP-SPY 60-session (breadth proxy), XLY-XLP 60-session (cyclical vs defensive leadership).
SET=long (default): SPY/QQQ data.bars 1999+, IEF/RSP/XLY/XLP replaced by 60-session curve change and QQQ-SPY (no long history); SET=full: all 12 features from DB closes 2015-11+ (short pool). Cut at 2026-11-30.
Query = every 5th session 2020+. Pool = sessions whose 60-session outcome is complete at the query (s + 61 <= q).
Features z-scored on the pool only. K = 30 nearest (Euclidean), greedy, at least 20 sessions apart (one per episode).
Outcome = SPY close(q+1) -> close(q+1+h), h = 5/20/60, plus the 20-session adverse move (min close / entry - 1).
Baselines: unconditional = pool mean; regime bucket = pool mean of the same VIX bucket (<15/15-20/20-30/30+) x SPY above /
below its 200-session average. Skill = squared error of the unconditional forecast minus squared error of the forecast
(> 0 = better). Tilt = sign(forecast - unconditional) x realized (long/short SPY timing, % per h). Tests use non-
overlapping queries (step h) in each half; IS 2020-23, OOS 2024+; pass = same sign, |t| > 2 both halves, BH q < 0.10."""
import numpy as np, pandas as pd, ttt_common as C
from engine.diary import fred_csv

import os
K, GAP, HS = 30, 20, (5, 20, 60)
SET = os.environ.get("SET", "long")
if SET == "long":       # cached Polygon+EODHD SPY/QQQ from 1999 (EODHD now answers 402, so no other long ETF history)
    from engine import data
    px = pd.DataFrame({t: data.bars(t, "1999-03-10")["adj_close"] for t in ("SPY", "QQQ")})
else:                   # DB closes (2015-11+): adds rates, breadth and sector leadership, but a short pool
    px = C.closes(["SPY", "RSP", "XLY", "XLP", "IEF"], start="1998-01-01")
px = px[px.index <= "2026-11-30"].dropna(subset=["SPY"])                                                     # last full month Nov 2026
idx = px.index
f = {s: fred_csv(s).reindex(idx, method="ffill").shift(1) for s in ("VIXCLS", "BAA10Y", "T10Y3M")}
spy = px.SPY
r60 = lambda s: s / s.shift(60) - 1
X = pd.DataFrame({"vix": f["VIXCLS"], "dvix20": f["VIXCLS"].diff(20), "credit": f["BAA10Y"], "dcredit20": f["BAA10Y"].diff(20),
                  "curve": f["T10Y3M"], "spy20": spy / spy.shift(20) - 1, "spy60": r60(spy),
                  "trend": spy / spy.rolling(200).mean() - 1, "rv20": spy.pct_change().rolling(20).std() * 252 ** .5}, idx)
if SET == "long":
    X["dcurve60"] = f["T10Y3M"].diff(60); X["growth60"] = r60(px.QQQ) - r60(spy)
else:
    X["rates60"] = r60(px.IEF); X["breadth60"] = r60(px.RSP) - r60(spy); X["lead60"] = r60(px.XLY) - r60(px.XLP)
X = X.dropna()
print(f"features {X.index[0]:%Y-%m-%d} .. {X.index[-1]:%Y-%m-%d}, {len(X)} sessions; SPY bars from {idx[0]:%Y-%m-%d}")
pos = pd.Series(np.arange(len(idx)), idx)
S = spy.values
fwd = {h: pd.Series([S[i + 1 + h] / S[i + 1] - 1 if i + 1 + h < len(S) else np.nan for i in range(len(S))], idx) * 100 for h in HS}
mae = pd.Series([S[i + 1:i + 22].min() / S[i + 1] - 1 if i + 21 < len(S) else np.nan for i in range(len(S))], idx) * 100
vixb = pd.cut(X.vix, [0, 15, 20, 30, 999], labels=False)
cell = vixb * 2 + (X.trend > 0)
xi = pos[X.index].values

rows, ex = [], {}
qs = X.index[(X.index >= C.IS[0])][::5]
for q in qs:
    qi = pos[q]
    pool = X.index[xi + 61 <= qi]
    Xp = X.loc[pool]; mu, sd = Xp.mean(), Xp.std()
    Z = ((Xp - mu) / sd).values; zq = ((X.loc[q] - mu) / sd).values
    d = np.sqrt(((Z - zq) ** 2).sum(1))
    order = np.argsort(d); chosen = []
    pp = pos[pool].values
    for j in order:
        if all(abs(pp[j] - pp[k]) >= GAP for k in chosen):
            chosen.append(j)
            if len(chosen) == K:
                break
    m = pool[chosen]
    row = dict(q=q, dist=d[chosen].mean(), mae_fc=mae[m].mean(), mae_p10=mae[m].quantile(.1), mae=mae[q])
    same = pool[(cell[pool] == cell[q]).values]
    for h in HS:
        row.update({f"fc{h}": fwd[h][m].mean(), f"p10_{h}": fwd[h][m].quantile(.1), f"p90_{h}": fwd[h][m].quantile(.9),
                    f"unc{h}": fwd[h][pool].mean(), f"reg{h}": fwd[h][same].mean() if len(same) >= 30 else fwd[h][pool].mean(),
                    f"y{h}": fwd[h][q]})
    rows.append(row)
    ex[q] = m
R = pd.DataFrame(rows).set_index("q")

tests, acc = [], []
for h in HS:
    Rh = R.dropna(subset=[f"y{h}"]).iloc[::max(1, h // 5)]           # non-overlapping outcomes
    y, u = Rh[f"y{h}"], Rh[f"unc{h}"]
    for name, fc in (("analog", Rh[f"fc{h}"]), ("regime bucket", Rh[f"reg{h}"])):
        skill = (y - u) ** 2 - (y - fc) ** 2
        tilt = np.sign(fc - u) * y
        for lab, s in ((f"{name} skill vs unconditional h{h}", skill), (f"{name} tilt (long/short SPY) h{h}", tilt)):
            i, o = s[:C.IS[1]], s[C.OOS[0]:]
            tests.append(dict(item=3, test=lab, d_is=i.mean(), t_is=C.tstat(i), d_oos=o.mean(), t_oos=C.tstat(o),
                              d_all=s.mean(), t_all=C.tstat(s), nA=len(s), nB=np.nan))
        for per, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items():
            k = slice(a, b)
            ic = np.corrcoef(fc[k], y[k])[0, 1] if len(y[k]) > 3 else np.nan
            hit = ((np.sign(fc[k] - u[k]) == np.sign(y[k] - u[k])).mean() * 100)
            r2 = 1 - ((y[k] - fc[k]) ** 2).sum() / ((y[k] - u[k]) ** 2).sum()
            acc.append(dict(h=h, forecast=name, period=per, n=len(y[k]), IC=ic, hit_vs_unc=hit, R2_oos_vs_unc=r2 * 100))
    for per, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items():
        k = slice(a, b)
        acc.append(dict(h=h, forecast="unconditional", period=per, n=len(y[k]), IC=np.nan,
                        hit_vs_unc=np.nan, R2_oos_vs_unc=0.0))
T = C.judge(tests)
A = pd.DataFrame(acc)

# calibration and adverse moves (all weekly queries; overlapping, descriptive)
cal = []
for h in HS:
    Rh = R.dropna(subset=[f"y{h}"])
    for per, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items():
        x = Rh[a:b]
        cal.append(dict(h=h, period=per, n=len(x), below_p10=(x[f"y{h}"] < x[f"p10_{h}"]).mean() * 100,
                        above_p90=(x[f"y{h}"] > x[f"p90_{h}"]).mean() * 100, mean_fc=x[f"fc{h}"].mean(), mean_y=x[f"y{h}"].mean()))
Rm = R.dropna(subset=["mae"])
for per, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items():
    x = Rm[a:b]
    cal.append(dict(h="MAE20", period=per, n=len(x), below_p10=(x.mae < x.mae_p10).mean() * 100, above_p90=np.nan,
                    mean_fc=x.mae_fc.mean(), mean_y=x.mae.mean(), corr=np.corrcoef(x.mae_fc, x.mae)[0, 1]))

# tilt book on h=20 non-overlapping: tails and big-win isolation
Rh = R.dropna(subset=["y20"]).iloc[::4]
tilt20 = np.sign(Rh.fc20 - Rh.unc20) * Rh.y20
tl = pd.DataFrame([dict(group=f"analog tilt h20 {lab}", **C.tails(tilt20[a:b])) for lab, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items()]
                  + [dict(group=f"long SPY h20 {lab}", **C.tails(Rh.y20[a:b])) for lab, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items()]).set_index("group")
# Sharpe / Omega of 20-session blocks (annualized from 20-session returns)
def so(x):
    x = x / 100
    return f"Sharpe {x.mean() / x.std() * (252 / 20) ** .5:.2f}, Omega {x[x > 0].sum() / -x[x < 0].sum():.2f}, n {len(x)}"
blocks = "\n".join(f"- {lab}: analog tilt {so(tilt20[a:b])}; long SPY {so(Rh.y20[a:b])}" for lab, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items())

def show(q):
    m = ex[q]
    t = pd.DataFrame({h: fwd[h][m] for h in HS}).assign(mae20=mae[m]).round(1)
    t.index = [f"{d:%Y-%m-%d}" for d in t.index]
    summ = pd.DataFrame({f"h{h}": fwd[h][m].describe(percentiles=[.1, .5, .9])[["count", "mean", "10%", "50%", "90%", "min"]] for h in HS}).round(2)
    return f"### {q:%Y-%m-%d} (mean distance {R.loc[q, 'dist']:.2f})\n\nMatches (date: SPY % at h5/h20/h60, 20-session adverse %):\n```\n" + \
        t.sort_index().to_string() + "\n```\nDistribution:\n```\n" + summ.to_string() + "\n```\n"

def nearest(d):
    return R.index[R.index.searchsorted(pd.Timestamp(d))]
latest = R.index[-1]
body = (f"Queries {len(R)} ({R.index[0]:%Y-%m-%d} .. {R.index[-1]:%Y-%m-%d}); feature history from {X.index[0]:%Y-%m-%d}.\n\n"
        "## Tests (non-overlapping queries; skill in %^2, tilt in % per h)\n\n```\n" + T.round(3).to_string() + "\n```\n\n"
        "## Forecast accuracy (IC = corr(forecast, realized); hit = sign vs unconditional agrees; R2 vs unconditional %)\n\n```\n" +
        A.round(3).to_string() + "\n```\n\n## Calibration (weekly queries, overlapping): % of outcomes below the analog p10 / above p90 (10 = calibrated)\n\n```\n" +
        pd.DataFrame(cal).round(2).to_string() + "\n```\n\n## h20 tilt vs long SPY: tails (non-overlapping 20-session blocks)\n\n```\n" +
        tl.round(2).to_string() + "\n```\n\n" + blocks + "\n\n## Example matches\n\n" +
        "".join(show(nearest(d)) for d in ("2020-03-20", "2022-06-17", "2024-08-05")) + show(latest))
C.write("ttt_3_market_similarity" + ("" if SET == "long" else "_full"), __doc__ + f"\n\nFeature set: {SET} ({', '.join(X.columns)}).", body)
