"""Short the news gap-down, open to close. gap_news: liquid stocks gapping down 20%+ kept falling during the session
(-2.3% open->close on average, every year but 2017). Known at the open only: the gap, the prior close and the
20-session median dollar volume (no same-day volume: gap_news's 3x volume filter used the full day's volume, a
look-ahead). Book: at the open of t short up to K names (largest gap first) at 1/K each, cover at the close; an
intraday short pays no borrow fee but needs a locate. COST per side (wide opening spreads). Settings picked on
2017-2021, 2022+ out of sample. A short pays -(close/open - 1).
  deck-stack exec backend -- python -m engine.experiments.gap_short"""
import os
import itertools
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.gap_news import panel

COST = 0.002


def prep():
    def build():
        p = panel()
        g = p.groupby("ticker")
        p["prev"] = g.close.shift()
        p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
        p["gap"] = p.open / p.prev - 1
        p["gapdays"] = g.date.diff().dt.days
        p = p[(p.gap <= -0.05) & (p.prev >= 1) & (p.dvol >= 5e5) & (p.gapdays <= 4)]
        return p.assign(oc=p.close / p.open - 1, lo=p.low / p.open - 1, hi=p.high / p.open - 1).reset_index(drop=True)
    return data._cached("gap_short_panel", build)


def book(s, K, sess):
    s = s.sort_values("gap").groupby("date").head(K)
    return s.groupby("date").oc.apply(lambda x: (-x - 2 * COST).sum() / K).reindex(sess).fillna(0)


def main():
    p = prep()
    sess = pd.DatetimeIndex(sorted(data.bars("SPY", "2017-01-01").index))
    sess = sess[sess >= p.date.min()]
    grid = dict(minpx=(1, 5, 10, 20), mindv=(1e6, 5e6, 2e7), gap=(.1, .15, .2, .3), K=(1, 3, 5, 10))
    rows = []
    for v in itertools.product(*grid.values()):
        k = dict(zip(grid, v))
        s = p[(p.prev >= k["minpx"]) & (p.dvol >= k["mindv"]) & (p.gap <= -k["gap"])]
        r = book(s, k["K"], sess)
        eq = (1 + r).cumprod()
        a, b = eq[:"2021-12-31"], eq[eq.index[eq.index < "2022-01-01"][-1]:]   # OOS from the 2021 close
        rows.append(dict(**k, n_yr=len(s) / 10, trade=-s.oc.mean() - 2 * COST, med=-s.oc.median(), win=(s.oc < -2 * COST).mean(),
                         is_cagr=stats(a)["cagr"], is_sh=stats(a)["sharpe"], oos_cagr=stats(b / b.iloc[0])["cagr"],
                         oos_sh=stats(b / b.iloc[0])["sharpe"], oos_dd=stats(b / b.iloc[0])["max_dd"]))
    t = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    f = lambda v: f"{v:+.3f}" if abs(v) < 10 else f"{v:.0f}"
    print(f"short gap-downs open->close, {COST:.1%} per side; top 15 by 2017-2021 Sharpe with 2022+")
    print(t.sort_values("is_sh", ascending=False).head(15).to_string(index=False, float_format=f))
    print("\nmedian of", len(t), "cells:", t[["trade", "is_cagr", "is_sh", "oos_cagr", "oos_sh"]].median().round(3).to_dict())
    best = t.sort_values("is_sh", ascending=False).iloc[0]
    s = p[(p.prev >= best.minpx) & (p.dvol >= best.mindv) & (p.gap <= -best["gap"])]
    r = book(s, int(best.K), sess)
    print("\nIS-best cell by year:", dict(best.round(3)))
    print((1 + r).groupby(r.index.year).prod().sub(1).to_string(float_format=lambda v: f"{v:+.1%}"))
    print("intraday high above the open (short's worst point): median", f"{s.hi.median():+.1%}", "90th pct", f"{s.hi.quantile(.9):+.1%}")
    _dst = data.ROOT / "gap_short_grid.csv"
    _tmp = str(_dst) + ".tmp"
    t.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)


if __name__ == "__main__":
    main()
