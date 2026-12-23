import pandas as pd, numpy as np
px = pd.read_pickle("clus_px.pkl"); B = pd.read_pickle("breadth.pkl"); B = B[B.index >= "2008-01-01"]
O = {k: px[k].Open.dropna() for k in ("QQQ","SPY","IWM","ARKK")}; C = {k: px[k].Close.dropna() for k in O}
def ev(sig, cool=21):
    out, last = [], None
    for d in sig[sig].index:
        if last is not None and (B.index.get_loc(d) - B.index.get_loc(last)) < cool: continue
        last = d; r = dict(d=d.date(), br=round(100*B.rsi25_sp[d]))
        for k in ("QQQ","IWM","ARKK"):
            c, o = C[k], O[k]
            if d not in c.index or c.index.get_loc(d)+1 >= len(c): continue
            i = c.index.get_loc(d); e = o.iloc[i+1]
            for n in (21, 63):
                r[f"{k}{n}"] = round(100*(c.iloc[i+n]/e-1), 1) if i+n < len(c) else np.nan
            r[f"{k}min21"] = round(100*(c.iloc[i+1:i+22].min()/e-1), 1)
        out.append(r)
    return pd.DataFrame(out)
pd.set_option("display.width", 250)
for name, s in (("index RSI<25 >= 10%", B.rsi25_sp >= .10), ("index RSI<25 >= 5%", B.rsi25_sp >= .05), ("HV RSI<25 >= 25%", B.rsi25_hv >= .25),
                ("index RSI<25 >=10% then falls below 5% (washout over)", (B.rsi25_sp < .05) & (B.rsi25_sp.rolling(10).max() >= .10))):
    E = ev(s); print(f"\n=== {name}: {len(E)} episodes"); print(E.to_string(index=False))
    for k in ("QQQ21","QQQ63","IWM21","IWM63"):
        x = E[k].dropna(); print(f"  {k}: win {100*(x>0).mean():.0f}% ({len(x)}) avg {x.mean():+.1f}")
# baseline
for k in ("QQQ","IWM"):
    c, o = C[k][C[k].index >= "2008-01-01"], O[k][O[k].index >= "2008-01-01"]
    r21 = (c.shift(-21) / o.shift(-1) - 1).dropna(); r63 = (c.shift(-63)/o.shift(-1)-1).dropna()
    print(f"baseline {k}: any day 21d win {100*(r21>0).mean():.0f}% avg {100*r21.mean():+.1f}; 63d win {100*(r63>0).mean():.0f}% avg {100*r63.mean():+.1f}")
