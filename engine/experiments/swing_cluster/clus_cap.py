"""Cluster rule on S&P 400 (mid) and S&P 600 (small) names (today's lists). Cluster counted on the original ~500-name signal set (clus2.pkl)."""
import pandas as pd, numpy as np, yfinance as yf
from swing_scanner import scan
old = pd.read_pickle("clus2.pkl"); ds = old.d.values
have = set(old.tk)
MID = [t for t in open("sp400.txt").read().split() if t not in have]; SM = [t for t in open("sp600.txt").read().split() if t not in have]
px = yf.download(MID + SM, start="2007-01-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
px.to_pickle("cap_px.pkl"); rows = []
for tk in MID + SM:
    try: b = px[tk].dropna()
    except KeyError: continue
    if len(b) < 250: continue
    o, h, c = b.Open.values, b.High.values, b.Close.values
    vr = (b.Volume / b.Volume.rolling(50).mean().shift()).values; dv = (b.Close * b.Volume).rolling(50).mean().values
    for d, _, k, dd, r, x in scan(tk, b.Close, len(b)):
        if not k.startswith("BUY RSI"): continue
        i = b.index.get_loc(pd.Timestamp(d))
        if i + 64 > len(b) or b.index[i] < pd.Timestamp("2008-01-01"): continue
        e = o[i+1]; xp = c[i+63]
        for j in range(i+1, i+64):
            if h[j] >= e*1.1: xp = max(e*1.1, o[j]); break
        dt = b.index[i].to_datetime64()
        rows.append(dict(tk=tk, cap="mid" if tk in MID else "small", d=b.index[i], dd=100*dd, vr=vr[i], dv=dv[i], res=100*(xp/e-1),
                         clus=int(((ds <= dt) & (ds > dt - np.timedelta64(7, "D"))).sum())))
T = pd.DataFrame(rows); T.to_pickle("clus_cap.pkl")
T = T[T.vr >= 1.3]; T["era"] = np.where(T.d.dt.year >= 2021, "21+", "pre"); T["m"] = T.d.dt.to_period("M")
def s(k, g):
    if not len(g): return
    w = lambda x: f"{100*(x.res>0).mean():3.0f}%({len(x)})" if len(x) else "-"
    mm = g.groupby("m").res.mean()
    print(f"{k:34s} n {len(g):4d} win {100*(g.res>0).mean():3.0f}%  pre {w(g[g.era=='pre'])} 21+ {w(g[g.era=='21+'])}  avg {g.res.mean():+5.1f}  losers {g[g.res<=0].res.mean():+5.1f}  months {len(mm)} pos {100*(mm>0).mean():.0f}%")
for cap in ("mid", "small"):
    g = T[T.cap == cap]; s(f"{cap} all", g); s(f"{cap} cluster>=10", g[g.clus >= 10]); s(f"{cap} cluster<10", g[g.clus < 10])
