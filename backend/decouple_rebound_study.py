#!/usr/bin/env python
"""Decouple & Rebound event study (mirror of decouple_rebound.pine). At each SPY recovery trigger (SPY DD crosses
above 0 after a >=7% selloff) compare names that were decoupled (DD>0 while SPY DD<0, last W bars) AND have
high upside capture vs the rest: next 20/60d excess return, recovery beta.
Run: PANELS=... python decouple_rebound_study.py   Env: W(10) CAP(250) UPMIN(1.2) TH(0.07)"""
# Relative strength in SPY selloffs -> leadership/upside beta in the recovery? Event study.
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
import sortino_dd_scanner as S
b = S.pickle.load(open(S.PANELS, "rb")); uni = list(b["common"]); mc_m = b["mktcap_usd"]
cd = S.load_candles(uni + ["SPY"])
def prep(d): d = d[~d.index.duplicated()].sort_index(); return d[d.Close > 0]
def dd(d):
    o4 = (d.Open + d.High + d.Low + d.Close) / 4
    return S.compute_indicators(d.Close.to_frame("t"), o4.to_frame("t"))["dd_score"]["t"]
spy = prep(cd["SPY"]); idx = spy.index[spy.index >= "2015-01-01"]; sc = spy.Close.reindex(idx); sdd = dd(spy).reindex(idx)
C, D, EL = {}, {}, {}
for tk in uni:
    if tk not in cd: continue
    d = prep(cd[tk])
    if len(d) < 400: continue
    c = d.Close; dv = (c * d.Volume).rolling(63, min_periods=20).mean()
    mc = mc_m[tk].reindex(d.index, method="ffill") if tk in mc_m else pd.Series(np.nan, d.index)
    el = (pd.Series(np.arange(len(d)) >= 300, d.index)) & (dv >= S.MINVOL) & (mc >= 1e9)   # NaN mcap is NOT eligible
    C[tk] = c.reindex(idx); D[tk] = dd(d).reindex(idx); EL[tk] = el.reindex(idx).fillna(False)
C = pd.DataFrame(C); D = pd.DataFrame(D); EL = pd.DataFrame(EL).astype(bool)
R = C.pct_change(fill_method=None); sr = sc.pct_change()
# episodes: SPY >= TH below its running high -> trigger = first day SPY DD crosses back above 0
TH = float(os.environ.get("TH", 0.07)); ev = []; hi_i = 0; inside = False; prev = sdd.shift(1)
for k in range(1, len(idx)):
    if not inside:
        if sc.iloc[k] > sc.iloc[hi_i]: hi_i = k
        if sc.iloc[k] / sc.iloc[hi_i] - 1 <= -TH: inside = True; low_i = k
    else:
        if sc.iloc[k] < sc.iloc[low_i]: low_i = k
        if sdd.iloc[k] > 0 and prev.iloc[k] <= 0:
            ev.append((hi_i, low_i, k)); inside = False; hi_i = k
# Indicator at recovery trigger t (all trailing data, known at close t):
#  decoupled = stock DD > 0 while SPY DD < 0 on any of the last W bars
#  upCap/downCap = capture ratios over CAP bars (stock sum on SPY up/down days / SPY sum)
W = int(os.environ.get("W", 10)); CAP = int(os.environ.get("CAP", 250)); UPMIN = float(os.environ.get("UPMIN", 1.2))
up = sr.clip(lower=0); dn = sr.clip(upper=0)
UPC = R.mul(sr > 0, axis=0).rolling(CAP, min_periods=CAP // 2).sum().div(up.rolling(CAP).sum(), axis=0)
DNC = R.mul(sr < 0, axis=0).rolling(CAP, min_periods=CAP // 2).sum().div(dn.rolling(CAP).sum(), axis=0)
DEC = (D.gt(0) & (sdd < 0).values[:, None]).rolling(W, min_periods=1).max().astype(bool)
rows = []
for p, lo, t in ev:
    if idx[t] < pd.Timestamp("2016-01-01") or t + 20 >= len(idx): continue
    ok = EL.iloc[t] & C.iloc[t].notna() & UPC.iloc[t].notna(); tk = ok[ok].index
    if len(tk) < 50: continue
    f = {}
    for h in (20, 60):
        if t + h < len(idx): fr = C.iloc[t + h][tk] / C.iloc[t][tk] - 1; f[h] = fr - fr.mean()
    post = R.iloc[t + 1:t + 61][tk]; spost = sr.iloc[t + 1:t + 61]
    df = pd.DataFrame({"dec": DEC.iloc[t][tk], "hiup": UPC.iloc[t][tk] >= UPMIN, "upc": UPC.iloc[t][tk], "dnc": DNC.iloc[t][tk],
                       "beta_post": post.apply(lambda x: x.cov(spost)) / spost.var(), "f20": f.get(20), "f60": f.get(60)})
    df["ev"] = idx[t]; rows.append(df)
A = pd.concat(rows)
A["grp"] = np.select([A.dec & A.hiup, A.dec, A.hiup], ["SETUP dec+hiUp", "dec only", "hiUp only"], "neither")
print(f"W={W} CAP={CAP} UPMIN={UPMIN}  episodes {A.ev.nunique()}")
g = A.groupby(["ev", "grp"])[["f20", "f60", "beta_post"]].mean().groupby("grp").mean().mul([100, 100, 1])
g["n/ep"] = A.groupby(["ev", "grp"]).size().groupby("grp").mean().round(0)
g["ep win60"] = A.groupby(["ev", "grp"]).f60.mean().unstack().pipe(lambda u: (u.gt(0)).sum() / u.notna().sum()) 
print(g.round(2))
s = A.groupby("ev").apply(lambda x: x[x.grp == "SETUP dec+hiUp"].f60.mean() * 100 if (x.grp == "SETUP dec+hiUp").any() else np.nan)
print("SETUP excess next60 per episode:\n", s.round(1).to_string())
