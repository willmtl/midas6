"""beta3 10% QQQ dip book (topn_dip_pick / topn_dip_iter), standalone variants, 2018+, point-in-time top 50.
Base: buy the top 3 by 252d beta at the first close 10% below the QQQ high, equal weight (daily rebalanced, as
there), hold to the QQQ high, cash 0% otherwise. "tradable" exits at the close of the new-high day (the base holds
through the last under-water day, known one day late). Variants, each changing one thing vs tradable base:
  exits  fixed 60/120/250 sessions (next dip skipped while holding); trailing 15/25% off the basket's best close since
         entry (entry included); trend stop = QQQ close below its 200d SMA after entry, then wait for the next dip
         ("next dip") or rebuy the same names when QQQ closes back above the SMA in the episode ("reclaim").
  picks  k 5/10; beta lookback 126/504 (>= 252 obs); inverse 60d vol weights.
  size   exposure = min(1, 30% / basket 20d realized vol to the prior close), idle cash at T-bill (DTB3).
Not redone: half at 10% + half at 20% dip = topn_dip_iter "dip+dd20" (30.2% Sh 1.06 DD -53.6).
Cells: CAGR Sharpe DD | Sharpe 2018-21 / 2022+ | time in market. 15 variants vs base.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/beta3_explore.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.mag7_dip_pick import episodes
from engine.experiments.topn_dip_pick import universe, prices, stats, START

N = 50
qqq = data.bars("QQQ", "2016-12-01").adj_close; qr = qqq.pct_change(); idx = qqq.index
sma = qqq.rolling(200).mean()
eps = [e for e in episodes(qqq, 0.10) if e[1] >= START]
unis = {e[1]: universe(e[1])[:100] for e in eps}
px = prices(sorted({t for u in unis.values() for t in u}), idx); ret = px.pct_change()
unis = {d: [t for t in u if t in px][:N] for d, u in unis.items()}  # as topn_dip_iter: drop names without bars, then top N
tb = (data.fred("DTB3").reindex(idx).ffill().shift() / 100 / 252).fillna(0)   # FRED lag 1
full = qr.loc[START:].fillna(0)


def pick(d, k=3, lb=252, w="ew"):
    i = idx.get_loc(d)
    live = [t for t in unis[d] if pd.notna(px[t].iloc[i - 252]) and pd.notna(px[t].iloc[i])]
    q = qr.iloc[max(i - lb + 1, 1):i + 1]; r = ret[live].loc[q.index]
    beta = r.apply(lambda c: c.cov(q)) / q.var()
    names = beta.nlargest(k).index
    wt = 1 / ret[names].iloc[i - 59:i + 1].std() if w == "iv" else pd.Series(1.0, names)
    return wt / wt.sum()


def basket(wt, a, b):
    """Daily returns of the basket from the close of session a to the close of session b (positions)."""
    return (ret[wt.index].iloc[a + 1:b + 1].fillna(0) * wt).sum(axis=1)


def book(exit_="high", k=3, lb=252, w="ew", base=False, vt=None):
    r, pos = pd.Series(0.0, idx), pd.Series(0.0, idx); busy = -1
    for e in eps:
        a = idx.get_loc(e[1]); end = idx.get_loc(e[4]) + (0 if base else 1); end = min(end, len(idx) - 1)
        if a <= busy:
            continue
        wt = pick(e[1], k, lb, w)
        if exit_ == "high":
            segs = [(a, end)]
        elif exit_.startswith("fix"):
            segs = [(a, min(a + int(exit_[3:]), len(idx) - 1))]
        elif exit_.startswith("trail"):
            x = basket(wt, a, end); eq = (1 + x).cumprod(); dd = eq / np.maximum(eq.cummax(), 1) - 1
            hit = dd[dd <= -int(exit_[5:]) / 100]
            segs = [(a, idx.get_loc(hit.index[0]) if len(hit) else end)]
        else:  # trend stop: next dip | reclaim
            segs, s, inn = [], a, True
            for j in range(a + 1, end + 1):
                below = qqq.iloc[j] < sma.iloc[j]
                if inn and below:
                    segs.append((s, j)); inn = False
                    if exit_ == "trend_next":
                        break
                elif not inn and not below:
                    s, inn = j, True
            if inn:
                segs.append((s, end))
        for s, t in segs:
            r.iloc[s + 1:t + 1] += basket(wt, s, t).to_numpy(); pos.iloc[s + 1:t + 1] = 1
        busy = segs[-1][1]
    if vt:
        rv = r.where(pos > 0).rolling(20, min_periods=10).std().shift() * 252 ** .5
        lev = (vt / rv).clip(upper=1).fillna(1).where(pos > 0, 0)
        r = lev * r + (1 - lev) * tb
        pos = lev
    return r.loc[START:], pos.loc[START:]


sh = lambda r: r.mean() / r.std() * 252 ** .5 if r.std() else np.nan
print(f"{len(eps)} QQQ 10% episodes 2018+, top {N}. QQQ B&H {stats(full)}  (CAGR Sharpe DD | Sh 2018-21 / 2022+ | in)")
for name, kw in (("base (as topn_dip_pick)", dict(base=True)), ("tradable base", {}),
                 ("fixed 60", dict(exit_="fix60")), ("fixed 120", dict(exit_="fix120")), ("fixed 250", dict(exit_="fix250")),
                 ("trail 15%", dict(exit_="trail15")), ("trail 25%", dict(exit_="trail25")),
                 ("200d stop, next dip", dict(exit_="trend_next")), ("200d stop, reclaim", dict(exit_="trend_reclaim")),
                 ("k 5", dict(k=5)), ("k 10", dict(k=10)), ("beta 126d", dict(lb=126)), ("beta 504d", dict(lb=504)),
                 ("inverse-vol weights", dict(w="iv")), ("vol target 30% + T-bill", dict(vt=.30)),
                 ("tradable base + T-bill", dict(vt=1e9))):
    r, p = book(**kw)
    print(f"  {name:26} {stats(r)} | {sh(r[:'2021']):4.2f} / {sh(r['2022':]):4.2f} | in {(p > 0).mean():.0%}")
for e in eps:
    print(e[1].date(), e[4].date(), list(pick(e[1]).index))
