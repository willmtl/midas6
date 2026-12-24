"""Real QQQ wheel with put sizing by regime (lagged one day): VIX-scaled or QQQ-drawdown-scaled lev."""
import sys, numpy as np, pandas as pd
DATA, REPO = sys.argv[1:3]; sys.argv = ["real.py", DATA, REPO, "none"]
exec(open(f"{DATA}/real.py").read().replace("assert old in src\nns=WH.__dict__; ns['TAKE']=None; exec(src.replace(old,new),ns)", "ns=WH.__dict__; ns['TAKE']=None"))
O = pd.read_pickle("opt.pkl"); vx = pd.Series(O["vix"], index=O["days"]).reindex(s).ffill().shift(1).bfill()
q = S.astype(float); qdd = (q / q.rolling(252, min_periods=20).max() - 1).shift(1).fillna(0)
V = {
 "vix: min(1, 18/VIX)": np.minimum(1, 18 / vx), "vix: min(1, 15/VIX)": np.minimum(1, 15 / vx), "vix: min(0.8, 15/VIX)": np.minimum(.8, 15 / vx),
 "vix: 1.0 <20, 0.5 >=20": pd.Series(np.where(vx < 20, 1.0, 0.5), s), "vix: 0.8 <20, 0.4 >=20": pd.Series(np.where(vx < 20, .8, .4), s),
 "qqq dd: 1.0 > -5%, 0.5 else": pd.Series(np.where(qdd > -.05, 1.0, .5), s), "qqq dd: 0.8 > -5%, 0.4 else": pd.Series(np.where(qdd > -.05, .8, .4), s),
 "qqq dd: 1.0 > -10%, 0.5 else": pd.Series(np.where(qdd > -.10, 1.0, .5), s),
}
out = {}
for name, lv in V.items():
    lv = pd.Series(lv, index=s).clip(0.2, 1.5)
    for j in range(5): out[(name, j)] = run(None, j, lev=lv)[0].reindex(s).ffill()
    st_ = [WH.stats(out[(name, j)]) for j in range(5)]
    print(f"{name:32s} avg lev {lv.mean():.2f}: cagr {100*np.mean([x['cagr'] for x in st_]):.1f} sharpe {np.mean([x['sharpe'] for x in st_]):.2f} dd {100*np.mean([x['max_dd'] for x in st_]):.1f} worst {100*min(x['max_dd'] for x in st_):.1f}", flush=True)
pd.to_pickle(out, "dd_wheel_dyn.pkl")
