"""Final QQQ wheel on local ThetaData closing quotes (engine/.cache/qqq_dte12/real.py setup) + washout cluster book. argv: datadir repo"""
import sys, numpy as np, pandas as pd
DATA, REPO = sys.argv[1:3]
sys.argv = ["real.py", DATA, REPO, "none"]
src_ = open(f"{DATA}/real.py").read()
src_ = src_.replace("assert old in src\nns=WH.__dict__; ns['TAKE']=None; exec(src.replace(old,new),ns)", "ns=WH.__dict__; ns['TAKE']=None")
assert "assert old in src" not in src_
exec(src_)
E = []
for j in range(5):
    e, lg = run(None, j); E.append(e.reindex(s).ffill())
    st_ = WH.stats(E[-1]); print(f"wheel start offset {j}: {100*st_['cagr']:.2f} / {st_['sharpe']:.2f} / {100*st_['max_dd']:.2f}", flush=True)
pd.DataFrame({f"j{j}": e for j, e in enumerate(E)}).to_csv(sys.argv[0].replace("real.py", "") + "wheel_qqq_equity.csv") if False else None
pd.DataFrame({f"j{j}": e for j, e in enumerate(E)}).to_pickle("C:/Users/William/AppData/Local/Temp/claude/s/364692681050/scratchpad/swing/wheel_qqq_eq.pkl")
