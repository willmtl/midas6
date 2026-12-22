#!/usr/bin/env python
"""Decouple & Rebound strategy (see decouple_rebound.pine). Two legs, signal at close t, earn from t+1:
 - base: every 40 bars hold the top 3 $1B+ names by capture ratio (250-bar upside / downside capture vs SPY, upside >= 1.2)
 - event: when SPY DD crosses back above 0 after a >=5% selloff, switch to the top 2 names that were decoupled (DD > 0 while
   SPY DD < 0, last 40 bars) for 60 bars; back to base early if SPY closes below the selloff low.
 - regime: base-leg days go to cash when SPY closed below its 100-bar SMA the day before (event leg unaffected).
2016-2026, 0.2%/side: 47.7% CAGR, Sharpe 1.01, maxDD -48.5% (SPY 14.9%/0.88/-33.7%); ex-2020 27.8%. 5/3 names: 43.3%/1.05/-47%;
15/8: 35.9%/1.13/-32%. Walk-forward 2018-2026 (each year picks k/ek and SMA0/100/200 by trailing CAGR): 41.4%/0.92/-58%, picks 3/2 every
year since 2020 (SPY 14.5%). Liquidity floors and a downside-capture floor tested worse.
(Before the cache fix that excluded unknown-mcap names, e.g. penny stock VNUED, this read 71.3%; earlier walk-forwards used that data.) Run decouple_rebound_cache.py first."""
import itertools, os, sys
import numpy as np, pandas as pd
Z = pd.read_pickle(os.environ.get("DRS_CACHE", "drs_cache.pkl")); C, D, EL, sc, sdd = Z["C"], Z["D"], Z["EL"], Z["sc"], Z["sdd"]
idx = C.index; R = C.pct_change(fill_method=None).clip(-0.9, 3)
import pickle; BK = pickle.load(open(os.environ.get("PANELS", "/app/.data/panels.pkl"), "rb"))["bankrupt_tk"]
for tk in set(C.columns) & BK:   # bankrupt: last print -> -100% next day
    li = C[tk].last_valid_index(); p = idx.get_loc(li)
    if p + 1 < len(idx): R.iloc[p + 1, R.columns.get_loc(tk)] = -1.0
sr = sc.pct_change().fillna(0)
sma200 = sc.rolling(200).mean()
def caps(n):
    up = sr.clip(lower=0).rolling(n).sum(); dn = sr.clip(upper=0).rolling(n).sum()
    u = R.mul(sr > 0, axis=0).rolling(n, min_periods=n // 2).sum().div(up, axis=0)
    d = R.mul(sr < 0, axis=0).rolling(n, min_periods=n // 2).sum().div(dn, axis=0)
    return u, d
UPC, DNC = caps(250)
DECN = D.gt(0) & (sdd < 0).values[:, None]
def episodes(th):
    ev = []; hi = 0; inside = False
    for k in range(1, len(idx)):
        if not inside:
            if sc.iloc[k] > sc.iloc[hi]: hi = k
            if sc.iloc[k] / sc.iloc[hi] - 1 <= -th: inside = True; lo = k
        else:
            if sc.iloc[k] < sc.iloc[lo]: lo = k
            if sdd.iloc[k] > 0 and sdd.iloc[k - 1] <= 0: ev.append((k, lo)); inside = False; hi = k
    return ev
EVS = {th: episodes(th) for th in (0.03, 0.04, 0.05, 0.07, 0.10)}
DECW = {w: DECN.rolling(w, min_periods=1).max().astype(bool) for w in (10, 20, 40)}
M60 = C / C.shift(60) - 1
PICKS = []
_P = pickle.load(open(os.environ.get("PANELS", "/app/.data/panels.pkl"), "rb")); SECT = {**_P["delisted_sector"], **_P["surv_sector"]}
EVM = pd.Series(False, idx)   # days held by the event leg (last run with th != "cont")
def run(cost=0.0, th=0.07, w=10, upmin=1.2, rank="upc", k=10, hold=60, base="spy", bear=False, stop=None, nstop=None, scap=None, req=None):
    dec = DECW[w]; ret = (sr if isinstance(base, str) and base == "spy" else base if isinstance(base, pd.Series) else pd.Series(0.04 / 252, idx)).copy(); ntr = 0
    if th == "cont": EVS["cont"] = [(t, t) for t in range(260, len(idx), hold)]
    evs = [e for e in EVS[th] if idx[e[0]] >= pd.Timestamp("2016-01-01")]
    for j, (t, lo) in enumerate(evs):
        if bear and sc.iloc[t] < sma200.iloc[t]:
            if bear == "cash": ret.iloc[t + 1:min(t + hold, len(idx) - 1) + 1] = 0.04 / 252
            continue
        ok = EL.iloc[t] & (dec.iloc[t] | (th == "cont")) & (UPC.iloc[t] >= upmin) & C.iloc[t].notna()
        if req == "dd": ok &= D.iloc[t] > 0                          # name's own DD score positive at selection
        if req == "m60": ok &= M60.iloc[t] > 0                       # name up over the last 60 bars
        if req == "sma": ok &= C.iloc[t] > C.iloc[max(t - 199, 0):t + 1].mean()   # name above its 200-bar SMA
        tk = ok[ok].index
        if len(tk) == 0: continue
        sc_ = {"upc": UPC.iloc[t], "cr": UPC.iloc[t] / DNC.iloc[t].clip(lower=0.1), "dd": D.iloc[t], "m60": M60.iloc[t], "lowdn": -DNC.iloc[t]}[rank][tk]
        order = sc_.sort_values(ascending=False).index
        if scap:   # max scap names per sector
            n_, keep = {}, []
            for x in order:
                if n_.get(SECT.get(x), 0) < scap: keep.append(x); n_[SECT.get(x)] = n_.get(SECT.get(x), 0) + 1
            order = keep
        pick = pd.Index(order[:k])
        end = min(t + hold, len(idx) - 1, evs[j + 1][0] if j + 1 < len(evs) else 10**9)
        seg = R.iloc[t + 1:end + 1][pick].fillna(0)
        if stop == "spylow" and th != "cont":   # failed recovery: SPY closes below the selloff low -> back to base
            br = np.where(sc.iloc[t + 1:end + 1].values < sc.iloc[lo])[0]
            if len(br): seg = seg.iloc[:br[0] + 1]
        if nstop is not None:   # name's DD closes below nstop -> that name sits in cash from the next bar
            seg = seg.where(~(D.iloc[t + 1:end + 1][pick] < nstop).shift(1, fill_value=False).cummax(), 0.0)
        if th != "cont": EVM.loc[seg.index] = True
        # buy-and-hold basket (weights drift)
        PICKS.append((idx[t], th, list(pick)))
        eq = (1 + seg).cumprod().mean(axis=1) * (1 - 2 * cost); r = eq.pct_change(); r.iloc[0] = eq.iloc[0] - 1
        ret.loc[r.index] = r.values; ntr += 1
    full = ret.copy(); ret = ret[ret.index >= "2016-01-01"]; eq = (1 + ret).cumprod(); yrs = len(ret) / 252
    return dict(cagr=eq.iloc[-1] ** (1 / yrs) - 1, sh=ret.mean() / ret.std() * 252 ** .5, mdd=(eq / eq.cummax().clip(lower=1) - 1).min(), n=ntr, ret=full,
                yr=ret.groupby(ret.index.year).apply(lambda x: (1 + x).prod() - 1))
spy = sr[sr.index >= "2016-01-01"]; e = (1 + spy).cumprod()
print(f"SPY  cagr {e.iloc[-1]**(252/len(spy))-1:.1%}  sh {spy.mean()/spy.std()*252**.5:.2f}  mdd {(e/e.cummax().clip(lower=1)-1).min():.1%}")
if __name__ == "__main__":
    c = run(cost=0.002, th="cont", w=40, rank="cr", k=3, hold=40)
    o = run(cost=0.002, th=0.05, w=40, rank="cr", k=2, hold=60, stop="spylow", base=c["ret"])
    off = (sc < sc.rolling(100).mean()).shift(1, fill_value=False) & ~EVM   # regime: base leg to cash below SPY SMA100
    r = o["ret"].where(~off, 0.04 / 252); r = r[r.index >= "2016-01-01"]; e = (1 + r).cumprod()
    o.update(cagr=e.iloc[-1] ** (252 / len(r)) - 1, sh=r.mean() / r.std() * 252 ** .5, mdd=(e / e.cummax().clip(lower=1) - 1).min(),
             yr=r.groupby(r.index.year).apply(lambda x: (1 + x).prod() - 1))
    print(f"strategy cagr {o['cagr']:.1%} sh {o['sh']:.2f} mdd {o['mdd']:.1%}\n", (o["yr"] * 100).round(1).to_string())
    print("latest picks:", PICKS[-1])
