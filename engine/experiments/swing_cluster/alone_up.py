"""Stock rising on its own vs with the crowd. Event: up >= 4% on volume >= 1.5x (any trend). 'alone' = few other names up >= 4% that day.
Outcome from next open: 21d / 63d return minus SPY over the same window; +10% limit or 63d close win rate. ~1,500 names (today's lists), 2008+."""
import pandas as pd, numpy as np
px1 = pd.read_pickle("clus_px.pkl"); px2 = pd.read_pickle("cap_px.pkl")
names = [t for t in px1.columns.get_level_values(0).unique() if t not in ("QQQ","SPY","IWM","ARKK","^VIX")] + list(px2.columns.get_level_values(0).unique())
spy = px1["SPY"]; days = spy.Close.dropna().index; days = days[days >= "2008-01-01"]
so, sc = spy.Open.reindex(days), spy.Close.reindex(days); qr = px1["QQQ"].Close.pct_change().reindex(days)
R, V, ev = {}, {}, []
for tk in names:
    b = (px1[tk] if tk in px1.columns.get_level_values(0) else px2[tk]).dropna()
    b = b[b.index >= "2007-01-01"]
    if len(b) < 300: continue
    R[tk] = b.Close.pct_change().reindex(days)
for tk in names:
    if tk not in R: continue
    b = (px1[tk] if tk in px1.columns.get_level_values(0) else px2[tk]).dropna().reindex(days)
    r = R[tk]; vr = b.Volume / b.Volume.rolling(50).mean().shift(); dd = b.Close / b.Close.rolling(252, min_periods=60).max() - 1
    hi = b.Close >= b.Close.rolling(252, min_periods=60).max()
    o, h, c = b.Open.values, b.High.values, b.Close.values
    for i in np.flatnonzero(((r >= .04) & (vr >= 1.5)).values):
        if i + 64 >= len(days) or not np.isfinite(o[i+1]): continue
        e = o[i+1]; xp = c[i+63]
        for j in range(i+1, i+64):
            if h[j] >= e*1.1: xp = max(e*1.1, o[j]); break
        ev.append((tk, days[i], r.iloc[i], vr.iloc[i], dd.iloc[i], bool(hi.iloc[i]), qr.iloc[i],
                   100*(c[i+21]/e - sc.iloc[i+21]/so.iloc[i+1]), 100*(c[i+63]/e - sc.iloc[i+63]/so.iloc[i+1]), 100*(xp/e-1)))
E = pd.DataFrame(ev, columns=["tk","d","ret","vr","dd","newhi","qqq","x21","x63","t10"])
Rd = pd.DataFrame(R); E["nup"] = ((Rd >= .04).sum(1) / Rd.notna().sum(1)).reindex(E.d).values   # share of names up >= 4% that day
E.to_pickle("alone_up.pkl"); print(len(E))
