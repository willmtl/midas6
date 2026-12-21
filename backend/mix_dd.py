"""Cutting the mix's drawdown (21d 4% day swing trades, N=5, idle cash in the Mag 7 momentum book): swing stops,
QQQ switch variants (exit only below the 200d by a band, half invested below), top 3 instead of top 2.
A change must win on 2013-19 and 2020+ separately. Each line: full 2013+ | 2013-19 | 2020+ (CAGR / DD / Sharpe)."""
import numpy as np, pandas as pd
from mag7 import P, Q, mom, run, stats
from mix_beta import trades
from swing_portfolio import sim

ma = Q.rolling(200).mean()


def band(b):
    """in above the 200d, out only after closing b below it"""
    s = pd.Series(np.where(Q > ma, 1., np.where(Q < ma * (1 - b), 0., np.nan)), Q.index)
    return s.ffill().fillna(0)


SW = {"QQQ > 200d (base)": band(0), "out at 3% below 200d": band(.03), "out at 5% below 200d": band(.05),
      "half invested below 200d": band(0) * .5 + .5, "always in": None}
T = {sl: trades(21, sl=sl) for sl in (-9, -.25, -.15, -.10)}
line = lambda r: f"{stats(r)} | {stats(r[:'2019'])} | {stats(r['2020':])}"
print(f"{'':44} 2013+ | 2013-19 | 2020+")
for lab, sw in SW.items():
    for K in (2, 3):
        mr = run(mom(P, K=K, sw=sw))
        mb = (1 + mr).cumprod()
        print(f"{lab + f', top {K}':44} momentum alone {line(mr)}")
        for sl, tr in T.items():
            if K == 2 or sl == -9:
                e = sim(tr, 5, .002, mb.index.to_series(), mb, True)[3]
                print(f"{'   + swing N=5, ' + ('no stop' if sl == -9 else f'stop {sl:.0%}'):44} {line(e.pct_change().fillna(0))}")
