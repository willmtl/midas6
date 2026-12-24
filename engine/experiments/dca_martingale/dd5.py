"""Real QQQ wheel with put sizing by regime (lagged one day): VIX-scaled or QQQ-drawdown-scaled lev."""
import sys, numpy as np, pandas as pd
DATA, REPO = sys.argv[1:3]; sys.argv = ["real.py", DATA, REPO, "none"]
exec(open(f"{DATA}/real.py").read().replace("assert old in src\nns=WH.__dict__; ns['TAKE']=None; exec(src.replace(old,new),ns)", "ns=WH.__dict__; ns['TAKE']=None"))
O = pd.read_pickle("opt.pkl"); vx = pd.Series(O["vix"], index=O["days"]).reindex(s).ffill().shift(1).bfill()
q = S.astype(float); qdd = (q / q.rolling(252, min_periods=20).max() - 1).shift(1).fillna(0)
V = {
 "flat 0.5": pd.Series(0.5, s), "flat 0.75": pd.Series(0.75, s),
 "martingale 0.5 / 0.75 at -10% / 1.0 at -20%": pd.Series(np.select([qdd <= -.20, qdd <= -.10], [1.0, .75], .5), s),
 "martingale 0.5 / 1.0 at -10%": pd.Series(np.where(qdd <= -.10, 1.0, .5), s),
 "martingale 0.5 / 0.75 at -5% / 1.0 at -10%": pd.Series(np.select([qdd <= -.10, qdd <= -.05], [1.0, .75], .5), s),
 "DCA ramp 0.5 + 2.5 x drawdown, max 1.0": pd.Series(np.minimum(1.0, .5 + 2.5 * (-qdd)), s),
}
out = {}
for name, lv in V.items():
    lv = pd.Series(lv, index=s).clip(0.2, 1.0)
    for j in range(5): out[(name, j)] = run(None, j, lev=lv)[0].reindex(s).ffill()
    st_ = [WH.stats(out[(name, j)]) for j in range(5)]
    print(f"{name:32s} avg lev {lv.mean():.2f}: cagr {100*np.mean([x['cagr'] for x in st_]):.1f} sharpe {np.mean([x['sharpe'] for x in st_]):.2f} dd {100*np.mean([x['max_dd'] for x in st_]):.1f} worst {100*min(x['max_dd'] for x in st_):.1f}", flush=True)
pd.to_pickle(out, "dd_wheel_mart.pkl")
