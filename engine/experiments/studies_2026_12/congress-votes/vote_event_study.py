#!/usr/bin/env python3
"""Do stocks named by a law move abnormally around the Congress votes on it?
Usage: vote_event_study.py prices.csv outdir     (prices: date index, adjusted closes, one column per ticker)
Abnormal return = stock return minus rolling 120d two-factor beta (SPY + sector ETF), betas lagged 11 sessions.
Day 0 = first session that closes after the vote. Returns are signed so + means 'moved the way the vote implied'.
Significance: basket's own trailing volatility per event, and a placebo that moves each law to random nearby dates."""
import sys, json
import numpy as np, pandas as pd
from vote_events import B, E
px = pd.read_csv(sys.argv[1], index_col=0); px.index = pd.to_datetime(px.index)
btc = px.pop("BTC-USD")
px = px[px["SPY"].notna() & (px.index < "2026-12-28")]
for t, d in {"OKLO": "2024-05-10", "SMR": "2022-05-03"}.items():   # before this they were blank-cheque shells
    px.loc[px.index < d, t] = np.nan
R = px.pct_change(fill_method=None)
W, LAG = 120, 11
EARLY = {"2025-07-03"}                                              # 1 pm close
WIN = {"run-up -10..-1": (-10, -1), "day 0": (0, 0), "days 1-5": (1, 5), "days 1-21": (1, 21), "days 1-63": (1, 63)}

def abnormal(t, sec, extra=None):
    f = {"m": R["SPY"]}
    if sec: f["s"] = R[sec] - R["SPY"]
    if extra is not None: f["x"] = extra
    F = pd.DataFrame(f); y = R[t]; ok = y.notna() & F.notna().all(axis=1)
    F, y = F.where(ok), y.where(ok)
    r = lambda x: x.rolling(W, min_periods=60).mean()
    k = list(F); mu, my = {a: r(F[a]) for a in k}, r(y)
    S = np.stack([np.stack([(r(F[a]*F[b]) - mu[a]*mu[b]).values for b in k], -1) for a in k], -2)
    c = np.stack([(r(F[a]*y) - mu[a]*my).values for a in k], -1)
    b = np.full(c.shape, np.nan); g = np.isfinite(S).all((1, 2)) & np.isfinite(c).all(1)
    b[g] = np.linalg.solve(S[g], c[g][..., None])[..., 0]
    b = pd.DataFrame(b, index=F.index, columns=k).shift(LAG)
    return y - (b * F).sum(axis=1, min_count=len(k))

def baskets(extra=None):
    return {n: pd.DataFrame({t: abnormal(t, s, extra) for t in tk if t in R}).mean(axis=1) for n, (tk, s) in B.items()}
AR = baskets()
idx = px.index
def day0(ts):
    ts = pd.Timestamp(ts); d = ts.normalize(); p = idx.searchsorted(d)
    close = 13 if str(d.date()) in EARLY else 16
    return p + 1 if p < len(idx) and idx[p] == d and ts.hour >= close else p
def car(a, p, w):
    lo, hi = p + w[0], p + w[1]
    if lo < 0 or hi >= len(a): return np.nan
    v = a[lo:hi+1]; return v.sum() if np.isfinite(v).all() else np.nan
def tst(v): v = np.asarray(v); return v.mean() / (v.std(ddof=1) / len(v)**.5)

rows = []
for law, b, sg, ch, ts, ok, yea, need, roll in E:
    a = AR[b].values; p = day0(ts); d = sg * (1 if ok else -1)
    sd = np.nanstd(a[p-LAG-W:p-LAG], ddof=1)
    r = dict(law=law, basket=b, chamber=ch, vote=ts, roll=roll, advanced=ok, yea=yea, need=need, sign=d, day0=str(idx[p].date()),
             n_stocks=int(sum(np.isfinite(R[t].iloc[p]) for t in B[b][0] if t in R)), close_vote=int((not ok) or yea - need <= 5), pos=p)
    for k, w in WIN.items(): r[k] = 100 * d * car(a, p, w)
    r["day0_t"] = r["day 0"] / 100 / sd; rows.append(r)
D = pd.DataFrame(rows)

rng = np.random.default_rng(7); N = 4000
def summary(S):
    out = {}
    for k, w in WIN.items():
        v = S[["law", "basket", k]].dropna(); obs = v[k].mean(); L = v.groupby(["law", "basket"])[k].mean()
        null = np.zeros(N); cnt = np.zeros(N)
        for (law, b), g in S.loc[v.index].groupby(["law", "basket"]):
            a = AR[b].values; cs = np.r_[0, np.nancumsum(a)]; bad = np.r_[0, np.cumsum(~np.isfinite(a))]
            sh = rng.integers(-250, 251, N)
            for p, d in zip(g.pos, g.sign):
                lo, hi = p + sh + w[0], p + sh + w[1] + 1; good = (lo >= 0) & (hi <= len(a))
                lo2, hi2 = np.clip(lo, 0, len(a)), np.clip(hi, 0, len(a)); good &= bad[hi2] == bad[lo2]
                null += np.where(good, 100 * d * (cs[hi2] - cs[lo2]), 0); cnt += good
        null = null / np.maximum(cnt, 1)
        out[k] = dict(n=len(v), laws=len(L), mean=round(obs, 2), median=round(v[k].median(), 2), hit=round(100 * (v[k] > 0).mean()),
                      t_by_law=round(tst(L), 2) if len(L) > 2 else None, placebo_p=round((1 + (np.abs(null - null.mean()) >= abs(obs - null.mean())).sum()) / (N + 1), 3))
    return pd.DataFrame(out).T
half = D.vote.sort_values().iloc[len(D)//2]
res = {"all": D, "passed or advanced": D[D.advanced == 1], "failed": D[D.advanced == 0], "close or failed": D[D.close_vote == 1],
       "comfortable": D[D.close_vote == 0], "first half": D[D.vote < half], "second half": D[D.vote >= half], "no crypto": D[D.basket != "crypto"]}
pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 99)
js = {}
for k, S in res.items(): t = summary(S); js[k] = t.to_dict("index"); print("\n##", k, "\n", t)
print(D.drop(columns=["roll", "pos", "yea", "need", "sign"]).round(2).to_string())
print("abs day-0 t>2:", (D.day0_t.abs() > 2).sum(), "of", len(D), "| mean |t|", D.day0_t.abs().mean().round(2))
x = btc.reindex(idx).pct_change(fill_method=None); A2 = baskets(x)["crypto"].values
print("crypto, bitcoin also removed:"); 
for _, r in D[D.basket == "crypto"].iterrows(): print(r.law, r.vote, round(100*r.sign*car(A2, r.pos, (0,0)), 2), round(100*r.sign*car(A2, r.pos, (1,5)), 2), round(100*r.sign*car(A2, r.pos, (1,21)), 2))
D.drop(columns="pos").round(3).to_csv(sys.argv[2] + "/events_results.csv", index=False); json.dump(js, open(sys.argv[2] + "/summary.json", "w"), indent=1)
