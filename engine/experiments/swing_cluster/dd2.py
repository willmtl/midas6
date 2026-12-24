import pandas as pd, numpy as np, glob, itertools
E = pd.read_pickle("dd_wheel.pkl"); idx = E[(1.0, 0)].index
O = pd.read_csv("cluster_sleeve.csv", index_col=0, parse_dates=True)
W = pd.concat([pd.read_csv(f, index_col=0, parse_dates=True) for f in sorted(glob.glob("../eq/wd*.csv"))], axis=1); W = W.loc[:, ~W.columns.duplicated()].ffill()
ew = W.loc[:, W.notna().mean() > .95].pct_change().fillna(0).mean(1).reindex(idx).fillna(0)
D = pd.read_pickle("opt.pkl"); tb = pd.Series(D["tb"], index=D["days"]).reindex(idx).ffill().fillna(0)
def m(r):
    e = (1+r).cumprod(); y = len(r)/252
    return 100*(e.iloc[-1]**(1/y)-1), r.mean()/r.std()*np.sqrt(252), 100*(e/e.cummax()-1).min()
rows = []
for L, book, k, wb in itertools.product((0.5, 0.6, 0.7, 0.8, 0.9, 1.0), ("x_hedged_K20", "x_hedged_K10", "x_unhedged_K20"), (0, 0.5, 1, 1.5, 2, 3), (0, .2, .4)):
    x = O[book].reindex(idx).fillna(0)
    res = []
    for j in range(5):
        rw = E[(L, j)].pct_change().fillna(0)
        r = (1-wb)*rw + wb*ew + k*x
        res.append((m(r), m(r[:"2023-12-31"]), m(r["2024":])))
    rows.append(dict(lev=L, book=book if k else "-", k=k, wheels_slice=wb, cagr=np.mean([a[0][0] for a in res]), sharpe=np.mean([a[0][1] for a in res]),
                     dd=np.mean([a[0][2] for a in res]), worst_dd=min(a[0][2] for a in res), is_cagr=np.mean([a[1][0] for a in res]), is_worst_dd=min(a[1][2] for a in res),
                     oos_cagr=np.mean([a[2][0] for a in res]), oos_worst_dd=min(a[2][2] for a in res), oos_sh=np.mean([a[2][1] for a in res])))
R = pd.DataFrame(rows).drop_duplicates(["lev","book","k","wheels_slice"]).round(2); R.to_pickle("dd2.pkl")
pd.set_option("display.width", 250)
print("== chosen on 2020-23 only: max IS cagr with IS worst dd > -10% (all offsets)")
print(R[R.is_worst_dd > -10].sort_values("is_cagr", ascending=False).head(12).to_string(index=False))
print("\n== full period: max cagr with worst dd > -10%")
print(R[R.worst_dd > -10].sort_values("cagr", ascending=False).head(12).to_string(index=False))
print("\n== reference: best without the book")
print(R[(R.worst_dd > -10) & (R.k == 0)].sort_values("cagr", ascending=False).head(4).to_string(index=False))
