"""Real QQQ wheel at put sizing lev x cash (rest in T-bills), 5 start offsets; saves equities."""
import sys, numpy as np, pandas as pd
DATA, REPO = sys.argv[1:3]; sys.argv = ["real.py", DATA, REPO, "none"]
exec(open(f"{DATA}/real.py").read().replace("assert old in src\nns=WH.__dict__; ns['TAKE']=None; exec(src.replace(old,new),ns)", "ns=WH.__dict__; ns['TAKE']=None"))
out = {}
for L in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
    for j in range(5):
        out[(L, j)] = run(None, j, lev=L)[0].reindex(s).ffill()
    st_ = [WH.stats(out[(L, j)]) for j in range(5)]
    print(f"lev {L}: cagr {100*np.mean([x['cagr'] for x in st_]):.1f} sharpe {np.mean([x['sharpe'] for x in st_]):.2f} dd {100*np.mean([x['max_dd'] for x in st_]):.1f} worst-offset dd {100*min(x['max_dd'] for x in st_):.1f}", flush=True)
pd.to_pickle(out, "dd_wheel.pkl")
