"""How does 'volatility-sized QQQ + puts above VIX 25' sit next to Midas6's saved wheel and live-stack daily equity?
Usage: python vix_with_stack.py OPT_REPO DATA_DIR QQQ MIDAS_BACKEND_DIR"""
import sys, pathlib, numpy as np, pandas as pd
src = (pathlib.Path(__file__).parent / "vix_combo.py").read_text().split('block("REAL quotes"')[0]; exec(compile(src, "combo", "exec"))
def eq(f):
    d = pd.read_csv(f"{sys.argv[4]}/{f}.csv", index_col=0, parse_dates=True); s = d["A+3D take 4x, wait" if "stack" in f else "wheel"].dropna(); s.index = s.index.normalize(); return (s.pct_change() if s.abs().median() > .5 else s).dropna()
CAP = 1.0; E_ = real(28); ix, ent, xi, P = E_; rv = RV.reindex(ix).bfill().values[ent]; v = VIX.reindex(ix).bfill().values[ent]; z, ex, col = sim(E_, TG / rv, v > 25); z0 = sim(E_, TG / rv, v > 25, False)[0]; rf = RF.reindex(ix)
puts = pd.Series(sim(E_, np.zeros(len(ent)), v > 25)[0], ix)
C = pd.DataFrame({"combo": z, "sized": z0, "hvputs": puts, "QQQ": UA.reindex(ix).pct_change().values - rf.values}, ix)
for f in ("_stack_equity", "_wheel_equity"): C[f[1:6]] = eq(f).reindex(ix) - rf
C = C.dropna(); R = rf.reindex(C.index).values; print(C.index[0].date(), C.index[-1].date(), len(C)); print(C.corr().round(2).to_string())
pr = lambda n, e, m=slice(None): "%5.1f %5.2f %5.1f" % tuple(met(e.values[m], R[m])[0]); a = C.index < "2024"
show = lambda n, e: print(f"{n:44}", pr(n, e), "|", pr(n, e, a), "|", pr(n, e, ~a))
print("cagr sharpe drop: all | to 2023 | 2024-25")
for k in C: show(k, C[k])
for b in ("stack", "wheel"):
    for w in (.1, .2, .3): show(f"{b} {1-w:.0%} + VIX combo {w:.0%}", (1 - w) * C[b] + w * C.combo); show(f"{b} {1-w:.0%} + T-bills {w:.0%}", (1 - w) * C[b])
hi = (VIX.reindex(C.index) > 25).astype(float).values
for w in (.2, .3): show(f"stack, {w:.0%} moved to VIX>25 puts while VIX>25", (1 - w * hi) * C["stack"] + w * hi * C.hvputs)
print("stack annual excess %/Sharpe by VIX: >25", round(C["stack"][hi > 0].mean() * 25200, 1), round(C["stack"][hi > 0].mean() / C["stack"][hi > 0].std() * 252**.5, 2), "| <=25", round(C["stack"][hi == 0].mean() * 25200, 1), round(C["stack"][hi == 0].mean() / C["stack"][hi == 0].std() * 252**.5, 2), "| puts >25", round(C.hvputs[hi > 0].mean() * 25200, 1))
w5 = (1 + C).rolling(5).apply(np.prod, raw=True) - 1; bad = w5.stack.nsmallest(60).index if hasattr(w5, "stack") and not callable(w5.stack) else w5["stack"].nsmallest(60).index
keep = []; 
for d in bad:
    if all(abs((d - k).days) > 7 for k in keep): keep.append(d)
print("stack's worst separate weeks (%):"); print((100 * w5.loc[keep[:10], ["stack", "combo", "QQQ"]]).round(1).to_string())
big = (1 + z).cumprod(); dv = C.index[(C["stack"] + 1).cumprod() / (C["stack"] + 1).cumprod().cummax() < .95]; print("days stack is >5% down:", len(dv), "corr then", C.loc[dv, ["combo", "stack"]].corr().iloc[0, 1].round(2))
