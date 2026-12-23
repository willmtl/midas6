from opt2 import *
import opt2
iwm = pd.read_pickle("clus_px.pkl")["IWM"].Close.reindex(days).ffill().values
def cut(T, n):   # exit at day-n close if below entry and target not yet hit
    out = []
    for j, tk, cl, p in T:
        if len(p) > n and p[n-1] < 1: p = p[:n]
        out.append((j, tk, cl, p))
    return out
base = trades("now", 10, .10, 63); rows = []
for name, T in (("no time cut", base), ("cut day 5 if red", cut(base, 5)), ("cut day 10 if red", cut(base, 10)), ("cut day 21 if red", cut(base, 21))):
    win = np.mean([t[3][-1] > 1 for t in T])
    for hname, arr in (("SPY", D["spy_c"]), ("IWM", iwm)):
        opt2.sc = arr
        for K, pdy, h in ((20, 2, 1.0), (40, 3, 1.0), (40, 3, 1.5)):
            e = port2(T, K, 1.0, pdy, 20, hedge=h); s = st(e); sp = st(e[e.index < "2021-01-01"]); s21 = st(e, "2021-01-01")
            rows.append(dict(exit=name, win=round(100*win, 1), hedge_with=hname, K=K, pday=pdy, h=h, **{k: round(v, 2) for k, v in s.items()}, xs_pre=round(sp["xs_sharpe"], 2), xs21=round(s21["xs_sharpe"], 2)))
            print(rows[-1], flush=True)
opt2.sc = D["spy_c"]; pd.DataFrame(rows).to_pickle("opt5.pkl")
