"""All variants, chosen on 2010-02..2020-12 by Sharpe over T-bills, then judged on 2021-01..2026-12. usage: grid.py <panel.npz> <out dir>"""
import sys, itertools, numpy as np, pandas as pd, multiprocessing as mp, port
p = port.load(sys.argv[1]); rf = pd.Series(p.rf, p.days); K = "score N sector entry exit reg w".split()
G = list(itertools.product(["m63", "m126", "m252x21", "m126/vol"], [5, 10, 20], [False, True], ["now", "dip"], ["rank", "e21", "e50"], ["none", "200d"], ["eq", "vol"]))
def one(g): return port.run(p, **dict(zip(K, g)))
def rnd(a): return port.run(p, rand=a[0], N=a[1], reg=a[2])
if __name__ == "__main__":
    with mp.Pool(4) as pool: R = pool.map(one, G, chunksize=8); RR = {(n, g): pool.map(rnd, [(s, n, g) for s in range(20)]) for n in (5, 10) for g in ("none", "200d")}
    pd.to_pickle((K, G, R), sys.argv[2] + "/grid.pkl")
    IS, OS = slice(None, "2020-12-31"), slice("2021-01-01", None); S = lambda r: {**{"is_" + k: v for k, v in port.stats(r[IS], rf).items()}, **{"oos_" + k: v for k, v in port.stats(r[OS], rf).items()}}
    T = pd.DataFrame([{**dict(zip(K, g)), **S(r), "invested": r.attrs["inv"], "trades": r.attrs["ntr"]} for g, r in zip(G, R)]).round(2); T.to_csv(sys.argv[2] + "/grid.csv", index=False)
    pd.set_option("display.width", 250); T = T.sort_values("is_sharpe", ascending=False)
    print("BENCHMARKS"); B = {k: pd.Series(p.etf[k][1], p.days).pct_change().loc["2010-02-02":] for k in ("QQQ", "SPY")}
    q = B["QQQ"]; on = pd.Series(p.reg["200d"], p.days).shift(1).reindex(q.index).fillna(False).astype(bool); B["QQQ above 200d else T-bills"] = q.where(on, rf.reindex(q.index))
    C = pd.DataFrame(p.c, p.days); B["all eligible members, equal weight"] = C.pct_change(fill_method=None).where(pd.DataFrame(p.elig, p.days).shift(1, fill_value=False)).mean(axis=1).loc["2010-02-02":]
    for k, b in B.items(): print(f"{k:40}", {a: round(v, 2) for a, v in S(b).items()})
    for k, v in RR.items(): print("random picks", k, "median of 20", pd.DataFrame([S(r) for r in v]).median().round(2).to_dict())
    print("\nTOP 15 BY 2010-2020 SHARPE"); print(T.head(15).to_string(index=False))
    print("\nTop 10% in-sample, median out of sample:", T.head(len(T) // 10)[["is_cagr", "is_sharpe", "oos_cagr", "oos_sharpe", "oos_dd"]].median().to_dict(), "| all variants:", T[["is_cagr", "is_sharpe", "oos_cagr", "oos_sharpe", "oos_dd"]].median().to_dict())
    print("rank corr IS vs OOS Sharpe %.2f" % T.is_sharpe.rank().corr(T.oos_sharpe.rank()), "| share of variants beating QQQ OOS: sharpe %.2f cagr %.2f" % ((T.oos_sharpe > S(q)["oos_sharpe"]).mean(), (T.oos_cagr > S(q)["oos_cagr"]).mean()))
    print("\nMARGINAL MEDIANS"); [print(T.groupby(k)[["is_cagr", "is_sharpe", "is_dd", "oos_cagr", "oos_sharpe", "oos_dd"]].median().round(2).to_string(), "\n") for k in K]
