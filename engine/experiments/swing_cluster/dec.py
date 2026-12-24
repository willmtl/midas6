import pandas as pd, numpy as np, yfinance as yf
from swing_scanner import scan
from hivol_u import U as HV
SP = sorted(set(open("spx_list.txt").read().split()) - set(HV))
px = yf.download(HV + SP + ["QQQ", "SPY", "IWM", "ARKK"], start="2025-06-01", auto_adjust=True, progress=False, group_by="ticker", threads=True)
for k in ("QQQ", "SPY", "IWM", "ARKK"):
    c = px[k].Close.dropna(); print(f"{k}: Dec {100*(c.iloc[-1]/c.loc[:'2026-11-28'].iloc[-1]-1):+.1f}%  off 52w high {100*(c.iloc[-1]/c.iloc[-252:].max()-1):+.1f}%")
for name, L in (("high-vol 85", HV), ("index ~410", SP)):
    dec, dd, sig = [], [], []
    for tk in L:
        try: b = px[tk].dropna()
        except KeyError: continue
        if len(b) < 130: continue
        c = b.Close; dec.append(c.iloc[-1]/c.loc[:'2026-11-28'].iloc[-1]-1); dd.append(c.iloc[-1]/c.iloc[-252:].max()-1)
        vr = b.Volume / b.Volume.rolling(50).mean().shift()
        for d, _, k, ddd, r, x in scan(tk, c, len(b)):
            if d >= pd.Timestamp("2026-11-01").date(): sig.append((pd.Timestamp(d), tk, k[:30], round(100*ddd), round(vr.loc[pd.Timestamp(d)], 2)))
    dec, dd = np.array(dec), np.array(dd)
    print(f"\n== {name}: n {len(dec)}  Dec median {100*np.median(dec):+.1f}%  down >10% in Dec {100*(dec<-.1).mean():.0f}%  "
          f"median off 52w high {100*np.median(dd):.0f}%  >50% off {100*(dd<-.5).mean():.0f}%")
    S = pd.DataFrame(sig, columns=["d", "tk", "k", "dd", "vr"])
    S["wk"] = S.d.dt.to_period("W"); S["typ"] = np.where(S.k.str.startswith("BUY RSI"), "BUY crash", np.where(S.k.str.startswith("BUY"), "BUY up-day", "WATCH"))
    S = S.drop_duplicates(["tk", "wk", "typ"])
    print(S.pivot_table(index="wk", columns="typ", values="tk", aggfunc="count").fillna(0).astype(int).to_string())
    print(S[S.d >= "2026-12-01"].sort_values("d").to_string(index=False))
