"""More drop streams sharing one T-bill-parked book: crash cluster>=10, crash cluster 5-9, up-day rule (4% day + vol) in clusters / with breadth."""
from opt2 import *
import opt
U = pd.read_pickle("clus2.pkl"); U = U[(U.rule=="up") & (U.vr >= 1.3)]
px1 = pd.read_pickle("clus_px.pkl")
for tk in U.tk.unique():
    if tk not in F:
        b = px1[tk].dropna().reindex(days); F[tk] = dict(o=b.Open.values, h=b.High.values, l=b.Low.values, c=b.Close.values, rsi=np.full(N, np.nan))
U = U[U.d.isin(di)].copy(); U["i"] = U.d.map(di)
def mk(df, tgt, mh):
    old = opt.S; opt.S = df; T = trades("now", 0, tgt, mh); opt.S = old; return T
base = S
streams = {
  "crash c>=10": mk(base[base.clus >= 10], .10, 63),
  "crash c5-9": mk(base[(base.clus >= 5) & (base.clus < 10)], .10, 63),
  "up c>=10": mk(U[U.clus >= 10], .10, 63),
  "up breadth5%": mk(U[U.rsi25_sp >= .05], .10, 63),
  "up all": mk(U, .10, 63),
}
for k, T in streams.items(): print(k, len(T), "win", round(100*np.mean([t[3][-1] > 1 for t in T]), 1))
combos = [("crash c>=10",), ("crash c>=10", "up breadth5%"), ("crash c>=10", "up c>=10"), ("crash c>=10", "crash c5-9"),
          ("crash c>=10", "crash c5-9", "up c>=10"), ("crash c>=10", "up all"), ("crash c>=10", "crash c5-9", "up all")]
rows = []
for cmb in combos:
    T = sorted(sum((streams[c] for c in cmb), []), key=lambda x: (x[0], -x[2]))
    for K, pdy, v0, h in ((20, 2, 20, 1.0), (30, 3, 20, 1.0), (40, 3, 20, 1.0), (20, 2, 20, 0.0)):
        e = port2(T, K, 1.0, pdy, v0, hedge=h); s = st(e); s21 = st(e, "2021-01-01"); sp = st(e[e.index < "2021-01-01"])
        rows.append(dict(streams="+".join(cmb), K=K, pday=pdy, hedge=h, **{k: round(v, 2) for k, v in s.items()}, xs_pre=round(sp["xs_sharpe"], 2), xs21=round(s21["xs_sharpe"], 2)))
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_pickle("opt4.pkl")
