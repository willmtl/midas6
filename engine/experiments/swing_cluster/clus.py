"""Washout clusters: all playbook BUY signals on 85 high-vol + ~410 index names (today's lists), 2008+, with cluster counts, holds, and a daily breadth series."""
import pandas as pd, numpy as np, yfinance as yf
from swing_scanner import scan
from hivol_u import U as HV
SP = sorted(set(open("spx_list.txt").read().split()) - set(HV))
ETF = ["QQQ", "SPY", "IWM", "ARKK", "^VIX"]
px = yf.download(HV + SP + ETF, start="2007-01-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
px.to_pickle("clus_px.pkl")
def rsi(c, n=14):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1/n).mean(); v = (-d.clip(upper=0)).ewm(alpha=1/n).mean(); return 100 - 100/(1+u/v)
rows, R, DD = [], {}, {}
for tk in HV + SP:
    try: b = px[tk].dropna()
    except KeyError: continue
    if len(b) < 250: continue
    o, h, l, c = b.Open.values, b.High.values, b.Low.values, b.Close.values
    R[tk] = rsi(b.Close); DD[tk] = b.Close / b.Close.cummax() - 1
    vr = (b.Volume / b.Volume.rolling(50).mean().shift()).values
    for d, _, k, dd, r, x in scan(tk, b.Close, len(b)):
        if not k.startswith("BUY"): continue
        i = b.index.get_loc(pd.Timestamp(d))
        if i + 2 > len(b): continue
        e = o[i+1]; xp = np.nan
        if i + 22 <= len(b):
            xp = c[i+21]
            for j in range(i+1, i+22):
                if h[j] >= e*1.2: xp = max(e*1.2, o[j]); break
        rng = h[i]-l[i]
        f = lambda n: 100*(c[i+n]/e-1) if i+n+1 <= len(b) else np.nan
        rows.append(dict(tk=tk, u="HV" if tk in HV else "SP", d=b.index[i], rule="crash" if "RSI first" in k else "up", dd=100*dd, vr=vr[i],
                         clpos=(c[i]-l[i])/rng if rng > 0 else np.nan, up=c[i]/c[i-1]-1, res=100*(xp/e-1) if xp == xp else np.nan,
                         h10=f(10), h21=f(21), h42=f(42), h63=f(63), h126=f(126)))
T = pd.DataFrame(rows); T.to_pickle("clus.pkl")
Rd = pd.DataFrame(R); Dd = pd.DataFrame(DD)
B = pd.DataFrame({"rsi25_hv": (Rd[[t for t in HV if t in Rd]] < 25).sum(1) / Rd[[t for t in HV if t in Rd]].notna().sum(1),
                  "rsi25_sp": (Rd[[t for t in SP if t in Rd]] < 25).sum(1) / Rd[[t for t in SP if t in Rd]].notna().sum(1),
                  "rsi30_sp": (Rd[[t for t in SP if t in Rd]] < 30).sum(1) / Rd[[t for t in SP if t in Rd]].notna().sum(1),
                  "dd50_hv": (Dd[[t for t in HV if t in Dd]] < -.5).mean(1), "n_hv": Rd[[t for t in HV if t in Rd]].notna().sum(1)})
B.to_pickle("breadth.pkl"); print(len(T), T.groupby(["u","rule"]).size().to_dict())
