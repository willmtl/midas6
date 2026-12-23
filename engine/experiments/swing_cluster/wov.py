import pandas as pd, numpy as np, glob
W = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("engine/reports/wheel_diversify_equity*.csv"))], axis=1)
W = W.loc[:, ~W.columns.duplicated()].ffill()
O = pd.read_csv("engine/reports/cluster_sleeve.csv", index_col=0, parse_dates=True)
D = pd.read_pickle("opt.pkl"); tb = pd.Series(D["tb"], index=D["days"])
R = W.pct_change().fillna(0)
def st(r):
    e = (1 + r).cumprod(); x = r - tb.reindex(r.index).fillna(0)
    return (100*(e.iloc[-1]**(252/len(e))-1), r.mean()/r.std()*np.sqrt(252), x.mean()/x.std()*np.sqrt(252), 100*(e/e.cummax()-1).min())
rows = []
for c in R:
    r = R[c]; x = O["x_hedged_K20"].reindex(r.index).fillna(0); x10 = O["x_hedged_K10"].reindex(r.index).fillna(0)
    a, b, b10 = st(r), st(r + x), st(r + x10)
    rows.append((c, *np.round(a, 2), *np.round(b[:3], 2), round(b[3], 1), *np.round(b10[1:3], 2), round(r.corr(x), 2)))
T = pd.DataFrame(rows, columns=["wheel","cagr","sh","xs","dd","+K20 cagr","+K20 sh","+K20 xs","+K20 dd","+K10 sh","+K10 xs","corr"])
pd.set_option("display.width", 220); print(T.sort_values("sh", ascending=False).head(20).to_string(index=False))
print("avg Sharpe gain K20:", round((T["+K20 sh"] - T.sh).mean(), 3), " xs gain:", round((T["+K20 xs"] - T["xs"]).mean(), 3))
# equal-weight basket of the top wheels (by Sharpe, chosen in-sample through 2023), daily rebalanced
IS = R[:"2023-12-31"]; sh_is = IS.mean()/IS.std()
for n in (3, 5, 8):
    top = sh_is.nlargest(n).index; r = R[top].mean(1); x = O["x_hedged_K20"].reindex(r.index).fillna(0)
    print(f"basket top{n} IS-Sharpe {list(top)}: alone {np.round(st(r),2)} | +K20 {np.round(st(r+x),2)} | +K10 {np.round(st(r+O['x_hedged_K10'].reindex(r.index).fillna(0)),2)} | OOS 2024+ alone/with {st(r['2024':])[1]:.2f}/{st((r+x)['2024':])[1]:.2f}")
