exec(open("wov.py").read().split("rows = []")[0])
x20 = O["x_hedged_K20"].reindex(R.index).fillna(0); x10 = O["x_hedged_K10"].reindex(R.index).fillna(0)
def line(name, r):
    a, i, o = st(r), st(r[:"2023-12-31"]), st(r["2024":])
    return f"{name:46s} all {a[0]:5.1f} / Sh {a[1]:.2f} / xs {a[2]:.2f} / dd {a[3]:6.1f} | IS Sh {i[1]:.2f} | OOS Sh {o[1]:.2f} dd {o[3]:5.1f}"
live = R.loc[:, (W.notna().mean() > .95)]          # wheels with full history
etf = [c for c in live if c.split()[0] in ("GLD","TLT","XLE","IWM","XLF","XLI","XLP","XLV","SLV","USO","EEM","FXI","EWZ","GDX","EFA","HYG","XOP","KRE","SMH","UNG","EWJ","FXE")]
print("wheels with full history:", live.shape[1], "ETFs:", len(etf))
C = live.corr().values; print("avg pairwise corr", round((C.sum()-len(C))/(len(C)**2-len(C)), 2))
def ivol(Rx, look=63):
    v = Rx.rolling(look).std().shift(1); w = (1/v).div((1/v).sum(1), axis=0); return (Rx * w).sum(1).where(w.notna().any(axis=1), Rx.mean(1))
for name, Rx in (("all wheels", live), ("ETF wheels only", live[etf]), ("single-name wheels only", live.drop(columns=etf))):
    ew = Rx.mean(1); iv = ivol(Rx)
    print(line(f"{name}: equal weight", ew)); print(line(f"{name}: equal weight + 1x book", ew + x20)); print(line(f"{name}: equal weight + K10 book", ew + x10))
    print(line(f"{name}: inverse-vol", iv)); print(line(f"{name}: inverse-vol + 1x book", iv + x20)); print(line(f"{name}: inverse-vol + K10 book", iv + x10))
