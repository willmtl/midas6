import pandas as pd, numpy as np
T = pd.read_pickle("hivol2.pkl"); T["era"] = np.where(T.d.dt.year >= 2021, "21+", "pre")
# cluster: how many names in the list gave any BUY in the 5 sessions up to the signal (washout breadth)
allb = T.d.sort_values().values
T["clus"] = [((allb <= d) & (allb > d - np.timedelta64(7, "D"))).sum() for d in T.d.values]
def line(k, g):
    w = lambda x: f"{100*(x.res>0).mean():3.0f}% ({len(x)})" if len(x) else "  -  "
    return f"{k:55s} n {len(g):3d} avg {g.res.mean():+5.1f} med {g.res.median():+5.1f} win {100*(g.res>0).mean():3.0f}%  pre {w(g[g.era=='pre'])}  21+ {w(g[g.era=='21+'])}  lose15 {100*(g.res<=-15).mean():3.0f}%  h63 {g.h63.mean():+5.1f}"
up = T[(T.rule=="up") & (T.vr >= 1.3)]
C = {"base": up.index == up.index, "close top 20%": up.clpos >= .8, "dd -20..-40": up.dd > -40, "up>=6%": up.up >= .06,
     "cluster>=3 names same week": up.clus >= 3, "cluster>=5": up.clus >= 5, "VIX>=25 or QQQ<200d": (up.vix >= 25) | (up.q200 < 0)}
C["close top20 + dd-20..-40"] = C["close top 20%"] & C["dd -20..-40"]
C["close top20 + up>=6%"] = C["close top 20%"] & C["up>=6%"]
C["close top20 + dd-20..-40 + up>=6%"] = C["close top20 + dd-20..-40"] & C["up>=6%"]
C["close top20 + cluster>=3"] = C["close top 20%"] & C["cluster>=3 names same week"]
C["close top20 + (VIX>=25 or QQQ<200d)"] = C["close top 20%"] & C["VIX>=25 or QQQ<200d"]
C["close top20 + dd-20..-40 + (VIX>=25|QQQ<200d)"] = C["close top20 + dd-20..-40"] & C["VIX>=25 or QQQ<200d"]
C["close top20 + listed>=2y + 1y vol<60%"] = C["close top 20%"] & (up.age >= 2) & (up.vol < .6)
print("== up-day rule, vol>=1.3x"); [print(line(k, up[m.values if hasattr(m,'values') else m])) for k, m in C.items()]
rs = T[(T.rule=="RSI25") & (T.vr >= 1.3)]
D = {"base": rs.index == rs.index, "cluster>=3": rs.clus >= 3, "cluster>=5": rs.clus >= 5, "cluster>=8": rs.clus >= 8, "cluster<3 (alone)": rs.clus < 3,
     "VIX>=25": rs.vix >= 25, "VIX>=25 + cluster>=5": (rs.vix >= 25) & (rs.clus >= 5), "gap up next open": rs.gap > 0,
     "close top 20%": rs.clpos >= .8, "stock up >=4% that day": rs.up >= .04}
print("== RSI25 rule, vol>=1.3x"); [print(line(k, rs[np.asarray(m)])) for k, m in D.items()]
print(up[(up.clpos>=.8)&(up.dd>-40)][["tk","d","up","dd","vr","res"]].sort_values("d").tail(15).to_string())
