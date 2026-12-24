"""Which playbook trades go bad? 4% day playbook on each year's point-in-time top 100 (mix_pit.py, 2017+, no hindsight).
Features known at the signal close (or at the next open, for the gap): split into quintiles and read the tails, not the mean:
bad = <= -10%, big = >= +20% (the target). Splits are chosen on 2017-23 and checked on 2024+."""
import numpy as np, pandas as pd
from mix_pit import BARS, play
from swing_scanner import rsi

spy = BARS["SPY"].Close if "SPY" in BARS else None
if spy is None:
    import yfinance as yf
    spy = yf.download("SPY", start="2015-01-01", progress=False, auto_adjust=True).Close.squeeze()
spy_dd, spy_200, spy_r5 = spy / spy.rolling(252).max() - 1, spy / spy.rolling(200).mean() - 1, spy.pct_change(5)
day_n = pd.Series([q[0] for q in play]).value_counts()   # signals entering the same day (crash-bounce clusters)

rows = []
for e, x, rk, t, r, _ in play:
    b = BARS[t]
    i = b.index.get_loc(e) - 1                              # signal day
    o, h, l, c, v = (b[k].values for k in ("Open", "High", "Low", "Close", "Volume"))
    C = b.Close
    ret = c[i] / c[i - 1] - 1
    s60 = np.std(np.diff(np.log(c[i - 60:i])))
    d = b.index[i]
    rows.append(dict(t=t, d=d, r=r, rule=rk,
                     drop=c[i] / c[max(0, i - 251):i + 1].max() - 1, rsi=rsi(C.iloc[max(0, i - 300):i + 1]).item(-1), day=ret, z=ret / s60,
                     vol=v[i] / v[i - 20:i].mean(), clv=(c[i] - l[i]) / (h[i] - l[i] + 1e-9), gap4=o[i] / c[i - 1] - 1,
                     ma50=c[i] / c[i - 50:i].mean() - 1, r21=c[i] / c[i - 21] - 1, r63=c[i] / c[i - 63] - 1, atr=np.mean((h[i - 20:i] - l[i - 20:i]) / c[i - 20:i]),
                     gapnext=o[i + 1] / c[i] - 1, spy_dd=spy_dd.asof(d), spy_200=spy_200.asof(d), spy_r5=spy_r5.asof(d), same_day=day_n.get(e, 0)))
T = pd.DataFrame(rows)
T["per"] = np.where(T.d.dt.year >= 2024, "2024+", "2017-23")


def tails(g):
    return pd.Series(dict(n=len(g), bad=(g.r <= -.1).mean(), big=(g.r >= .199).mean(), med=g.r.median(), q10=g.r.quantile(.1)))


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    print(f"{len(T)} trades; bad = <= -10%, big = >= +20%")
    print(T.groupby("per").apply(tails).round(3).to_string())
    F = ["drop", "rsi", "day", "z", "vol", "clv", "gap4", "ma50", "r21", "r63", "atr", "gapnext", "spy_dd", "spy_200", "spy_r5", "same_day"]
    print("\nquintiles (edges from 2017-23): bad% / big% per quintile, 2017-23 then 2024+")
    for f in F:
        q = T.loc[T.per == "2017-23", f].quantile([.2, .4, .6, .8]).values
        T["b"] = np.where(T[f].notna(), np.searchsorted(q, T[f].values), -1)   # NaN would sort into the top quintile
        g = T.groupby(["per", "b"]).apply(tails)
        cell = lambda p: " ".join(f"{100 * g.loc[(p, k), 'bad']:3.0f}/{100 * g.loc[(p, k), 'big']:<3.0f}" if (p, k) in g.index else "   -   " for k in range(5))
        print(f"{f:9} edges {' '.join(f'{x:+.3g}' for x in q):34} 2017-23 {cell('2017-23')} | 2024+ {cell('2024+')}")
