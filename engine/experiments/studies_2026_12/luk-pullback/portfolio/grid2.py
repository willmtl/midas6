"""Round 2. usage: grid2.py <panel.npz> <label> <mega|wide>. Same split: choose on 2010-2020 Sharpe over T-bills, judge on 2021-2026."""
import sys, itertools, numpy as np, pandas as pd, multiprocessing as mp, port
p = port.load(sys.argv[1]); rf = pd.Series(p.rf, p.days); lab, mode = sys.argv[2:4]
if mode == "mega": K = "score N top entry buf reg w freq exit".split(); G = list(itertools.product(["m63", "m126", "m252x21", "m126/vol"], [3, 5, 10], [20, 50, 100], ["now", "dip"], [1, 2], ["none", "200d"], ["eq", "vol"], ["M"], ["rank"]))
else: K = "score N sector entry exit reg w".split(); G = list(itertools.product(["m63", "m126", "m252x21", "m126/vol"], [5, 10, 20], [False, True], ["now", "dip"], ["rank", "e21", "e50"], ["none", "200d"], ["eq", "vol"]))
def one(g): return port.run(p, **dict(zip(K, g)))
def rnd(a): return port.run(p, rand=a[0], N=a[1], freq="M", top=a[2])
if __name__ == "__main__":
    with mp.Pool(2) as pool: R = pool.map(one, G, chunksize=8); RR = pool.map(rnd, [(s, 5, 50 if mode == "mega" else None) for s in range(20)])
    pd.to_pickle((K, G, R), f"/root/luk/{lab}.pkl"); IS, OS = slice(None, "2020-12-31"), slice("2021-01-01", None)
    S = lambda r: {**{"is_" + k: float(round(v, 2)) for k, v in port.stats(r[IS], rf).items()}, **{"oos_" + k: float(round(v, 2)) for k, v in port.stats(r[OS], rf).items()}}
    T = pd.DataFrame([{**dict(zip(K, g)), **S(r), "inv": round(r.attrs["inv"], 2), "trades": r.attrs["ntr"]} for g, r in zip(G, R)]); T.to_csv(f"/root/luk/{lab}.csv", index=False)
    pd.set_option("display.width", 250); T = T.sort_values("is_sharpe", ascending=False); q = S(pd.Series(p.etf["QQQ"][1], p.days).pct_change().loc["2010-02-02":])
    C = pd.DataFrame(p.c, p.days); E = pd.DataFrame(p.elig & (p.rkdv < 50) if mode == "mega" else p.elig, p.days).shift(1, fill_value=False)
    print("=====", lab, "variants", len(T)); print("QQQ", q); print("own universe, equal weight daily", S(C.pct_change(fill_method=None).where(E).mean(axis=1).loc["2010-02-02":])); print("random 5, median of 20", pd.DataFrame([S(r) for r in RR]).median().round(2).to_dict())
    print(T.head(12).to_string(index=False)); M = ["is_cagr", "is_sharpe", "is_dd", "oos_cagr", "oos_sharpe", "oos_dd"]
    print("top 10% IS -> median", T.head(len(T) // 10)[M].median().round(2).to_dict(), "\nall ->", T[M].median().round(2).to_dict())
    print("rank corr %.2f" % T.is_sharpe.rank().corr(T.oos_sharpe.rank()), "beat QQQ: IS sharpe %.0f%%, OOS sharpe %.0f%%, OOS cagr %.0f%%" % tuple(100 * x.mean() for x in (T.is_sharpe > q["is_sharpe"], T.oos_sharpe > q["oos_sharpe"], T.oos_cagr > q["oos_cagr"])))
    for k in K:
        if T[k].nunique() > 1: print(T.groupby(k)[M].median().round(2).to_string())
