import pandas as pd, numpy as np
exec(open("hivol2b.py").read().split("def line")[0])
rs = T[(T.rule=="RSI25") & (T.vr >= 1.3)].copy()
for lo in (8, 5):
    g = rs[rs.clus >= lo].copy(); g["wk"] = g.d.dt.to_period("M")
    e = g.groupby("wk").agg(n=("res","size"), avg=("res","mean"), win=("res", lambda x: 100*(x>0).mean()))
    print(f"\ncluster>={lo}: {len(e)} separate months, months with avg>0: {(e.avg>0).sum()}"); print(e.round(1).to_string())
up = T[(T.rule=="up") & (T.vr >= 1.3)]; g = up[(up.clpos>=.8)&(up.dd>-40)].copy(); g["m"] = g.d.dt.to_period("M")
e = g.groupby("m").res.mean(); print(f"\nup rule close top20 + dd-20..-40: {len(e)} months, positive {(e>0).sum()}")
