"""News-day washout bounce: a liquid stock that moves hard on heavy volume (news) and closes at the day's low tends to
bounce the next session (gap_news: $20+ gappers closing in the bottom 20% of the range, next day +1.2-1.6%). Signal at
day t: price >= MINPX at the prior close, 20-session median dollar volume >= MINDV, day volume >= RVOL x its median,
close-to-close move <= -DROP (or a 20%+ gap either way, `gap` mode), close in the bottom CL of the day's range. Book: buy
at the close of t (closing auction), sell at the close of t+1, at most K names a day equal weight (biggest drop first),
cash otherwise; COST per side. Settings are chosen on 2017-2021 only; 2022+ is the out-of-sample check.
  deck-stack exec backend -- python -m engine.experiments.gap_bounce"""
import os
import itertools
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.gap_news import panel

COST = 0.001


def prep():
    def build():
        p = panel()
        g = p.groupby("ticker")
        p["prev"] = g.close.shift()
        p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
        p["rvol"] = p.volume / g.volume.transform(lambda v: v.shift().rolling(20, min_periods=10).median())
        p["ret"] = p.close / p.prev - 1
        p["gap"] = p.open / p.prev - 1
        p["cl"] = ((p.close - p.low) / (p.high - p.low)).fillna(.5)
        p["nxt"] = g.close.shift(-1) / p.close - 1
        p["nxt_open"] = g.open.shift(-1) / p.close - 1
        p["gapdays"] = g.date.diff().dt.days
        p["nxtdays"] = -g.date.diff(-1).dt.days
        p = p[(p.prev >= 5) & (p.dvol >= 1e6) & (p.gapdays <= 4) & (p.nxtdays <= 4) & (p.rvol >= 1.5)]
        return p.drop(columns=["gapdays", "nxtdays"]).reset_index(drop=True)
    return data._cached("gap_bounce_panel", build)


def book(s, K, sess):
    """daily returns: equal weight of up to K signals (largest drop first), entry t close, exit t+1 close."""
    s = s.sort_values("ret").groupby("date").head(K)
    r = s.groupby("date").nxt.apply(lambda x: (x - 2 * COST).sum() / K)
    return r.reindex(sess).fillna(0)          # booked on the entry date; one day of holding


def main():
    p = prep()
    sess = pd.DatetimeIndex(sorted(p.date.unique()))
    grid = dict(minpx=(5, 10, 20), mindv=(1e6, 5e6, 2e7), rvol=(2, 3), drop=(.05, .1, .15), cl=(.1, .2), K=(1, 3, 5))
    rows = []
    for v in itertools.product(*grid.values()):
        k = dict(zip(grid, v))
        s = p[(p.prev >= k["minpx"]) & (p.dvol >= k["mindv"]) & (p.rvol >= k["rvol"]) & (p.ret <= -k["drop"]) & (p.cl <= k["cl"])]
        r = book(s, k["K"], sess)
        eq = (1 + r).cumprod()
        a, b = eq[:"2021-12-31"], eq["2021-12-31":]   # OOS from the 2021 year-end close
        b = b / b.iloc[0]
        rows.append(dict(**k, n=len(s), n_per_yr=len(s) / 10, trade=s.nxt.mean() - 2 * COST, med=s.nxt.median(),
                         is_cagr=stats(a)["cagr"], is_sh=stats(a)["sharpe"], oos_cagr=stats(b)["cagr"],
                         oos_sh=stats(b)["sharpe"], oos_dd=stats(b)["max_dd"]))
    t = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    f = lambda v: f"{v:+.3f}" if abs(v) < 10 else f"{v:.0f}"
    print("top 15 by in-sample (2017-2021) Sharpe, with their 2022+ results")
    print(t.sort_values("is_sh", ascending=False).head(15).to_string(index=False, float_format=f))
    print("\nmedian across all", len(t), "cells:", t[["trade", "is_cagr", "is_sh", "oos_cagr", "oos_sh"]].median().round(3).to_dict())
    best = t.sort_values("is_sh", ascending=False).iloc[0]
    print("\nIS-best cell by year:", best.to_dict())
    s = p[(p.prev >= best.minpx) & (p.dvol >= best.mindv) & (p.rvol >= best.rvol) & (p.ret <= -best["drop"]) & (p.cl <= best.cl)]
    r = book(s, int(best.K), sess)
    print((1 + r).groupby(r.index.year).prod().sub(1).to_string(float_format=lambda v: f"{v:+.1%}"))
    print("overnight (close -> next open) share of the next-day return:", round(s.nxt_open.mean() / s.nxt.mean(), 2))
    _dst = data.ROOT / "gap_bounce_grid.csv"
    _tmp = str(_dst) + ".tmp"
    t.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)


if __name__ == "__main__":
    main()
