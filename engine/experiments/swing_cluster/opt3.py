from opt2 import *
rows = []
for tgt, mh in ((.10, 63), (.10, 21), (.08, 21)):
    T = trades("now", 10, tgt, mh)
    for K, pdy, v0 in ((10, 99, None), (10, 2, 20), (20, 2, 20)):
        for h in (0.0, 0.5, 1.0, 1.5):
            e = port2(T, K, 1.0, pdy, v0, hedge=h); s = st(e); s21 = st(e, "2021-01-01"); spre = st(e[e.index < "2021-01-01"])
            rows.append(dict(tgt=tgt, mh=mh, K=K, pday=pdy, v0=v0, hedge=h, **{k: round(v, 2) for k, v in s.items()}, xs_pre=round(spre["xs_sharpe"], 2), xs21=round(s21["xs_sharpe"], 2)))
            print(rows[-1], flush=True)
pd.DataFrame(rows).to_pickle("opt3.pkl")
