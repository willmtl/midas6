"""Swing playbook on high-volatility growth names (today's list: survivor bias). 4% vs 8% up day, volume, depth."""
import pandas as pd, numpy as np, yfinance as yf
from swing_scanner import scan
U = "RKLB HOOD COIN PLTR SOFI IONQ MSTR AFRM UPST SNOW NET SHOP ROKU TSLA MARA RIOT RIVN LCID DKNG CVNA U ASTS OKLO SMCI APP SQ PYPL ZM DOCU CRWD DDOG MDB TTD ENPH SEDG FUBO PLUG NIO XPEV BILI SE MELI RBLX PATH AI CHWY ETSY W PINS SNAP LYFT UBER ABNB DASH NVDA AMD MU ARM CELH HIMS RDDT TOST S ZS OKTA TWLO BYND SPCE OPEN QS ACHR JOBY LUNR RGTI QBTS SOUN BBAI NU GME AMC".split()
px = yf.download(U, start="2015-01-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
rows = []
for day in (.04, .06, .08):
  for tk in U:
    try: b = px[tk].dropna()
    except KeyError: continue
    if len(b) < 250: continue
    o, h, c = b.Open.values, b.High.values, b.Close.values
    vr = (b.Volume / b.Volume.rolling(50).mean().shift()).values
    vol = (np.log(b.Close).diff().rolling(252).std() * np.sqrt(252)).values
    for d, _, k, dd, r, x in scan(tk, b.Close, len(b), day=day):
        i = b.index.get_loc(pd.Timestamp(d))
        if not k.startswith("BUY") or "4% day" not in k or i + 22 > len(b): continue
        e = o[i + 1]; out = {}
        for tgt in (.2, .3):
            xp = c[i + 21]
            for j in range(i + 1, i + 22):
                if h[j] >= e * (1 + tgt): xp = max(e * (1 + tgt), o[j]); break
            out[f"t{int(tgt*100)}"] = 100 * (xp / e - 1)
        rows.append(dict(day=day, tk=tk, d=b.index[i], dd=100*dd, vr=vr[i], vol=vol[i], age=(b.index[i]-b.index[0]).days/365,
                         low21=100*(l.min()/e-1) if len(l:=b.Low.values[i+1:i+22]) else np.nan,
                         h63=100*(c[i+63]/e-1) if i + 64 <= len(b) else np.nan, **out))
T = pd.DataFrame(rows); T.to_pickle("hivol.pkl")
def s(g):
    return pd.Series(dict(n=len(g), t20=g.t20.mean(), med=g.t20.median(), win=100*(g.t20>0).mean(), t30=g.t30.mean(),
                          h63=g.h63.mean(), low=g.low21.median(), big_loss=100*(g.t20<=-15).mean()))
T["v13"] = T.vr >= 1.3; T["era"] = np.where(T.d.dt.year >= 2021, "2021+", "pre")
pd.set_option("display.width", 200); pd.set_option("display.precision", 1)
print(T.groupby(["day", "v13"]).apply(s))
print(T[T.era=="2021+"].groupby(["day", "v13"]).apply(s))
t = T[(T.day==.04)&T.v13]
t["dep"] = pd.cut(t.dd, [-100,-70,-60,-50,-40,-20]); print(t.groupby("dep").apply(s))
t["young"] = t.age < 2; print(t.groupby("young").apply(s))
print(t[t.d.dt.year>=2025].sort_values("d")[["tk","d","dd","vr","t20","h63"]].to_string())
