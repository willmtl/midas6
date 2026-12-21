"""Only take the rebounds that work: gate the 21d 4% day swing trades on the market turning (QQQ, VIX) or wait for the
stock to confirm (close above the signal day's high). Per trade: n, mean, win, worst; mix N=5 with idle cash in the
momentum book (QQQ > 200d, top 2). A gate must win on 2013-19 and 2020+ separately."""
import pandas as pd, yfinance as yf
from mag7 import P, Q, mom, run, stats
from mix_beta import trades
from swing_portfolio import sim

vix = yf.download("^VIX", start="2011-01-01", progress=False, auto_adjust=True).Close.squeeze()
mb = (1 + run(mom(P, sw=Q > Q.rolling(200).mean()))).cumprod()
cal = mb.index.to_series()
q = lambda f: (lambda t, d: bool(f.asof(d)))
G = {"none": None,
     "QQQ > 10d avg": q(Q > Q.rolling(10).mean()),
     "QQQ > 20d avg": q(Q > Q.rolling(20).mean()),
     "QQQ 5d return > 0": q(Q.pct_change(5) > 0),
     "QQQ > 200d": q(Q > Q.rolling(200).mean()),
     "VIX < its 10d avg": q(vix < vix.rolling(10).mean()),
     "VIX 15% off its 20d high": q(vix < .85 * vix.rolling(20).max()),
     "QQQ > 10d avg and VIX < 10d avg": q((Q > Q.rolling(10).mean()) & (vix < vix.rolling(10).mean()).reindex(Q.index).fillna(False))}
f = lambda r: f"{len(r):4} {100 * r.mean():5.1f}% w{100 * (r > 0).mean():3.0f}% worst {100 * r.min():4.0f}%"
if __name__ == "__main__":
    print(f"{'':36} trades: n mean win worst (2013-19 | 2020+)          mix N=5: 2013+ | 2013-19 | 2020+")
    for lab, g in list(G.items()) + [("wait: close > signal high, 3d", "w3"), ("wait: close > signal high, 5d", "w5")] + [(f"wait {w}d: close > signal close", f"c{w}") for w in (2, 3, 4)]:
        T = trades(21, gate=None if isinstance(g, str) else g, wait=int(g[1]) if isinstance(g, str) else 0, above="c" if isinstance(g, str) and g[0] == "c" else "h")
        r = pd.Series([x[4] for x in T], [x[0] for x in T])
        e = sim(T, 5, .002, cal, mb, True)[3].pct_change().fillna(0)
        print(f"{lab:36} {f(r[:'2019'])} | {f(r['2020':])}   {stats(e)} | {stats(e[:'2019'])} | {stats(e['2020':])}")
