import sys, numpy as np, pandas as pd
DATA, REPO = sys.argv[1:3]; sys.argv = ["real.py", DATA, REPO, "none"]
exec(open(f"{DATA}/real.py").read().replace("assert old in src\nns=WH.__dict__; ns['TAKE']=None; exec(src.replace(old,new),ns)", "ns=WH.__dict__; ns['TAKE']=None"))
out = {}
for L in (0.6, 0.7, 0.8, 1.0):
    for stp in ((0.05, 5), (0.08, 5), (0.08, 10), (0.12, 5)):
        k = (L, stp)
        for j in range(5): out[k + (j,)] = run(None, j, lev=L, stop=stp)[0].reindex(s).ffill()
        st_ = [WH.stats(out[k + (j,)]) for j in range(5)]
        print(f"lev {L} stop {stp}: cagr {100*np.mean([x['cagr'] for x in st_]):.1f} sharpe {np.mean([x['sharpe'] for x in st_]):.2f} dd {100*np.mean([x['max_dd'] for x in st_]):.1f} worst {100*min(x['max_dd'] for x in st_):.1f}", flush=True)
pd.to_pickle(out, "dd_wheel_stop.pkl")
