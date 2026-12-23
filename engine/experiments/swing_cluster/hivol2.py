"""High-vol names, 4/6/8% day + vol>=1.3 (2nd-dip rule) and RSI25 deep rule: entry-day features -> which raise win rate, both eras."""
import pandas as pd, numpy as np, yfinance as yf
from swing_scanner import scan
from hivol_u import U
px = yf.download(U + ["QQQ", "^VIX"], start="2014-01-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
Q = px["QQQ"].dropna(); qc = Q.Close; vix = px["^VIX"].Close
q200 = qc / qc.rolling(200).mean() - 1; q20 = qc / qc.rolling(20).mean() - 1; qr = qc.pct_change(); q5 = qc.pct_change(5)
def rsi(c, n=14):
    d = c.diff(); u = d.clip(lower=0).ewm(alpha=1/n).mean(); v = (-d.clip(upper=0)).ewm(alpha=1/n).mean(); return 100 - 100/(1+u/v)
rows = []
for tk in U:
    try: b = px[tk].dropna()
    except KeyError: continue
    if len(b) < 250: continue
    o, h, l, c = b.Open.values, b.High.values, b.Low.values, b.Close.values
    vr = (b.Volume / b.Volume.rolling(50).mean().shift()).values
    lv = np.log(b.Close).diff(); vol = (lv.rolling(252).std()*np.sqrt(252)).values; v20 = (lv.rolling(20).std()*np.sqrt(252)).values
    s200 = (b.Close / b.Close.rolling(200).mean() - 1).values; s50 = (b.Close / b.Close.rolling(50).mean() - 1).values
    R = rsi(b.Close).values; ret = b.Close.pct_change().values
    lo63 = (b.Close / b.Close.rolling(63).min() - 1).values; r5 = b.Close.pct_change(5).values
    seen = set()
    for day in (.04, .06, .08):
        for d, _, k, dd, r, x in scan(tk, b.Close, len(b), day=day):
            if not k.startswith("BUY"): continue
            i = b.index.get_loc(pd.Timestamp(d))
            if i + 22 > len(b) or (i, k[:9]) in seen and "RSI" in k: continue
            seen.add((i, k[:9])); dt = b.index[i]
            e = o[i+1]; xp = c[i+21]; hit = 0
            for j in range(i+1, i+22):
                if h[j] >= e*1.2: xp = max(e*1.2, o[j]); hit = 1; break
            rng = h[i] - l[i]
            rows.append(dict(tk=tk, d=dt, rule="RSI25" if "RSI first" in k else "up", up=ret[i], dd=100*dd, vr=vr[i], vol=vol[i], v20=v20[i],
                 clpos=(c[i]-l[i])/rng if rng > 0 else np.nan, gap=o[i+1]/c[i]-1, prevhi=c[i] > h[i-1], s200=s200[i], s50=s50[i], rsi=R[i],
                 lo63=lo63[i], r5=r5[i], age=(dt-b.index[0]).days/365, q200=q200.get(dt, np.nan), q20=q20.get(dt, np.nan), qr=qr.get(dt, np.nan),
                 q5=q5.get(dt, np.nan), vix=vix.get(dt, np.nan), rel=ret[i]-qr.get(dt, 0), res=100*(xp/e-1), hit=hit,
                 h63=100*(c[i+63]/e-1) if i+64 <= len(b) else np.nan))
T = pd.DataFrame(rows).drop_duplicates(["tk", "d", "rule"]); T.to_pickle("hivol2.pkl"); print(len(T), T.rule.value_counts().to_dict())
