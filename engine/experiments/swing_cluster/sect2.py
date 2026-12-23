import pandas as pd, numpy as np
D = pd.read_pickle("sect_data.pkl"); R, RS, DD, O, H, C, EO, EC, days = (D[k] for k in ("R","RS","DD","O","H","C","EO","EC","days"))
sec = pd.read_csv("sectors.csv", index_col=0).sector.reindex(R.columns)
ETF = {"Information Technology": "XLK", "Financials": "XLF", "Energy": "XLE", "Health Care": "XLV", "Consumer Discretionary": "XLY",
       "Consumer Staples": "XLP", "Industrials": "XLI", "Materials": "XLB", "Utilities": "XLU", "Real Estate": "XLRE", "Communication Services": "XLC"}
allw = (RS < 25).sum(1) / RS.notna().sum(1); allu = (R >= .04).sum(1) / R.notna().sum(1)
eo, ec = EO.reindex(days), EC.reindex(days)
def fwd(e, i, n): 
    if i + n >= len(days) or not np.isfinite(eo[e].iloc[i+1]): return np.nan
    return 100*(ec[e].iloc[i+n]/eo[e].iloc[i+1] - ec.SPY.iloc[i+n]/eo.SPY.iloc[i+1])
def names_t10(names, i):
    out = []
    for tk in names:
        o, h, c = O[tk], H[tk], C[tk]
        if i + 64 >= len(days) or not np.isfinite(o[i+1]): continue
        e = o[i+1]; xp = c[i+63]
        for j in range(i+1, i+64):
            if h[j] >= e*1.1: xp = max(e*1.1, o[j]); break
        if np.isfinite(xp): out.append(100*(xp/e-1))
    return out
ev = []
for s, e in ETF.items():
    cols = sec.index[sec == s]
    w = (RS[cols] < 25).sum(1) / RS[cols].notna().sum(1); u = (R[cols] >= .04).sum(1) / R[cols].notna().sum(1)
    for kind, ser, ths in (("washout", w, (.2, .3, .4)), ("rally", u, (.2, .3, .4))):
        for th in ths:
            last = -99
            for i in np.flatnonzero((ser >= th).values):
                if i - last < 21: continue
                last = i; d = days[i]
                mk = allw.iloc[i] if kind == "washout" else allu.iloc[i]
                crashed = [tk for tk in cols if RS[tk].iloc[i] < 25 and DD[tk].iloc[i] <= -.3] if kind == "washout" else []
                t10 = names_t10(crashed, i)
                ev.append(dict(sector=s, etf=e, kind=kind, th=th, d=d, mkt=mk, x21=fwd(e, i, 21), x63=fwd(e, i, 63),
                               n_names=len(t10), win_names=np.mean([x > 0 for x in t10]) if t10 else np.nan, avg_names=np.mean(t10) if t10 else np.nan))
E = pd.DataFrame(ev); E.to_pickle("sect_events.pkl")
E["where"] = np.where(E.kind=="washout", np.where(E.mkt < .05, "sector alone", np.where(E.mkt >= .10, "market-wide", "mixed")),
                      np.where(E.mkt < .03, "sector alone", np.where(E.mkt >= .10, "market-wide", "mixed")))
E["era"] = np.where(E.d.dt.year >= 2021, "21+", "pre")
g = E.groupby(["kind", "th", "where"]).agg(n=("x63", "size"), etf_vs_spy_21=("x21", "mean"), etf_vs_spy_63=("x63", "mean"),
        etf_beat_63=("x63", lambda x: 100*(x > 0).mean()), names=("n_names", "sum"), names_win=("win_names", "mean"), names_avg=("avg_names", "mean"))
pd.set_option("display.width", 220); print(g.round(2).to_string())
print("\nsector-alone washouts, th 0.3:"); print(E[(E.kind=="washout")&(E.th==.3)&(E.where=="sector alone")][["d","etf","mkt","x21","x63","n_names","win_names","avg_names"]].round(2).to_string(index=False))
