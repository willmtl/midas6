#!/usr/bin/env python
"""Walk-forward of decouple_rebound_strategy (216 configs, 0.2%/side): each year pick the best config on prior years.
Result 2018-2026: select-by-Sharpe 32.3% CAGR / mdd -56%; select-by-CAGR 54.3% / -60%; SPY 14.5%. 2020 alone ~+220..770%;
ex-2020 the Sharpe-picked path is ~18%/yr vs SPY ~14%."""
import itertools
from decouple_rebound_strategy import *
base = {(k, h): run(cost=0.002, th="cont", w=40, rank="cr", k=k, hold=h)["ret"] for k in (5, 10) for h in (20, 40, 60)}
Rs = {}
for (bk, bh), b in base.items():
    for th, rk, k, h in itertools.product((0.04, 0.05, 0.07), ("cr", "lowdn"), (3, 5, 10), (40, 60)):
        Rs[(bk, bh, th, rk, k, h)] = run(cost=0.002, th=th, w=40, rank=rk, k=k, hold=h, stop="spylow", base=b)["ret"]
Rs = pd.DataFrame(Rs); Rs = Rs[Rs.index >= "2016"]; yrs = Rs.index.year
def cagr(x): return (1 + x).prod() ** (252 / len(x)) - 1
def sh(x): return x.mean() / x.std() * 252 ** .5
spy = sr[sr.index >= "2016"]
for crit in (sh, cagr):
    oos = []; print(f"\n== select by {crit.__name__} on all prior years")
    for Y in range(2018, 2027):
        tr = Rs[yrs < Y]; best = tr.apply(crit).idxmax(); te = Rs.loc[yrs == Y, best]; oos.append(te)
        print(f"{Y}  pick {best}  OOS {(1+te).prod()-1:+.1%}  median cfg {(1+Rs[yrs==Y]).prod().median()-1:+.1%}  SPY {(1+spy[spy.index.year==Y]).prod()-1:+.1%}")
    o = pd.concat(oos); e = (1 + o).cumprod(); s = spy[spy.index >= "2018"]; es = (1 + s).cumprod()
    m = Rs[Rs.index >= "2018"].median(axis=1)
    print(f"WF 2018-2026: cagr {cagr(o):.1%} sh {sh(o):.2f} mdd {(e/e.cummax().clip(lower=1)-1).min():.1%} | median-config cagr {cagr(m):.1%} | SPY cagr {cagr(s):.1%} sh {sh(s):.2f} mdd {(es/es.cummax().clip(lower=1)-1).min():.1%}")
print("\nconfigs:", Rs.shape[1], " in-sample best 2016-2026 cagr:", f"{Rs.apply(cagr).max():.1%}", " median:", f"{Rs.apply(cagr).median():.1%}")
