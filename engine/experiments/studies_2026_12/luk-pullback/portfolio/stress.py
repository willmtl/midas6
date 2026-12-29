"""Stress tests of the round-2 picks (top two by 2010-2020 Sharpe). usage: stress.py <panel.npz>"""
import sys, numpy as np, pandas as pd, port
p = port.load(sys.argv[1]); rf = pd.Series(p.rf, p.days); IS, OS = slice(None, "2020-12-31"), slice("2021-01-01", None)
A = dict(score="m63", N=5, top=50, entry="now", buf=1, reg="none", w="vol", freq="M", exit="rank"); B = dict(score="m63", N=5, top=100, entry="dip", buf=2, reg="none", w="eq", freq="M", exit="rank")
q = pd.Series(p.etf["QQQ"][1], p.days).pct_change().loc["2010-02-02":]
def f(r): a, b = port.stats(r[IS], rf), port.stats(r[OS], rf); return " | ".join("%5.1f%% / %4.2f / %5.1f%%" % (x["cagr"], x["sharpe"], x["dd"]) for x in (a, b))
print("CAGR / Sharpe over T-bills / max drawdown: 2010-20 | 2021-26\nQQQ".ljust(66), f(q))
rng = np.random.default_rng(1)
for nm, cfg in (("A giants, monthly top 5 by 3-month return", A), ("B top 100, enter on Luk dips", B)):
    r = port.run(p, **cfg); print("\n" + nm.ljust(45), f(r))
    print("50% A/B + 50% QQQ, daily rebalanced".ljust(45), f((r + q.reindex(r.index)) / 2))
    for lab, k in (("cost 20 bp a side", dict(cost=.002)), ("decide one day later", dict(lag=1))): print(lab.ljust(45), f(port.run(p, **{**cfg, **k})))
    O = [port.run(p, **{**cfg, "off": o}) for o in range(0, 21, 2)]
    X = pd.DataFrame([{**{"is_" + k: v for k, v in port.stats(x[IS], rf).items()}, **{"oos_" + k: v for k, v in port.stats(x[OS], rf).items()}} for x in O])
    print("other trading days of the month: median", X.median().round(2).to_dict(), "worst", X.min().round(2).to_dict())
    ALL = sum(O) / len(O); print("11 staggered tranches together".ljust(45), f(ALL))
    # single-name dependence, out of sample
    ban = []; 
    for t in ("NVDA", "TSLA", "SMCI", "PLTR", "MU", "SNDK", "AMD", "INTC"):
        if t in p.T: x = port.run(p, **{**cfg, "ban": (int(np.flatnonzero(p.T == t)[0]),)}); s = port.stats(x[OS], rf); print("  without", t, "OOS %.1f%% / %.2f" % (s["cagr"], s["sharpe"]), end=";")
    print()
    y = r[OS]; b = q.reindex(y.index); z = rf.reindex(y.index); X1 = np.column_stack([np.ones(len(y)), b - z]); co, res, *_ = np.linalg.lstsq(X1, y - z, rcond=None)
    e = (y - z) - X1 @ co; se = (np.linalg.inv(X1.T @ X1)[0, 0] * e.var()) ** .5; print("OOS beta to QQQ %.2f, alpha %.1f%%/yr, t %.2f" % (co[1], co[0] * 25200, co[0] / se))
    D = []; n = len(y); ya, ba, za = y.values, b.values, z.values
    for _ in range(2000):
        ix = (rng.integers(0, n, n // 21 + 1)[:, None] + np.arange(21)).ravel()[:n] % n; u, v = ya[ix] - za[ix], ba[ix] - za[ix]
        D.append((u.mean() / u.std() - v.mean() / v.std()) * 252 ** .5)
    print("OOS Sharpe minus QQQ, 90%% range %.2f to %.2f, chance <= 0: %.0f%%" % (*np.quantile(D, [.05, .95]), 100 * np.mean(np.array(D) <= 0)))
    yr = pd.DataFrame({"strategy": r, "QQQ": q}).groupby(lambda d: d.year).apply(lambda g: (1 + g).prod() - 1) * 100; print(yr.round(1).T.to_string())
    g = y.sort_values(); print("OOS CAGR without its 10 best days: %.1f%% (QQQ %.1f%%)" % tuple(((1 + s.sort_values().iloc[:-10]).prod() ** (252 / n) - 1) * 100 for s in (y, b)))
C = [port.run(p, rand=s, N=5, top=50, freq="M", buf=1, w="vol", exit="rank") for s in range(100)]
v = np.array([port.stats(x[OS], rf)["sharpe"] for x in C]); w = np.array([port.stats(x[IS], rf)["sharpe"] for x in C]); print("\n100 random 5-stock books from the same 50 giants: Sharpe IS median %.2f, 95th %.2f | OOS median %.2f, 95th %.2f" % (np.median(w), np.quantile(w, .95), np.median(v), np.quantile(v, .95)))
