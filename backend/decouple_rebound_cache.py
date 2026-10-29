#!/usr/bin/env python
"""Build the price/volume/DD/eligibility cache for decouple_rebound_strategy.py. Env: PANELS, DRS_CACHE."""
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
    el = (pd.Series(np.arange(len(d)) >= 300, d.index)) & (dv >= S.MINVOL) & (mc >= 1e9)   # unknown mcap is NOT eligible (old ~(mc < 1e9) let NaN-mcap penny stocks like VNUED in)
    C[tk] = c.reindex(idx); D[tk] = dd(d).reindex(idx); EL[tk] = el.reindex(idx).fillna(False)
C = pd.DataFrame(C); D = pd.DataFrame(D); EL = pd.DataFrame(EL).astype(bool)
R = C.pct_change(fill_method=None); sr = sc.pct_change()
pd.to_pickle(dict(C=C, D=D, EL=EL, sc=sc, sdd=sdd, H=pd.DataFrame({k: prep(cd[k]).High.reindex(idx) for k in C.columns}), L=pd.DataFrame({k: prep(cd[k]).Low.reindex(idx) for k in C.columns}), V=pd.DataFrame({k: prep(cd[k]).Volume.reindex(idx) for k in C.columns}), mc=pd.DataFrame({k: mc_m[k].reindex(idx, method="ffill") for k in C.columns if k in mc_m})), os.environ.get("DRS_CACHE", "drs_cache.pkl"))
