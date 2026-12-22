"""Robustness of the Investing.com first-mention long (news_pr_burst): drop events within 90 days after the 2024-04..06
feed gap, by-year returns, beta/alpha vs SPY, placebo (same tickers, dates shifted +-180 days).
  deck-stack exec backend -- python -m engine.experiments.inv_check"""
import contextlib, io
import numpy as np, pandas as pd
from engine.metrics import stats
from engine.experiments import news_pr_burst as nb, activist_13d as a

with contextlib.redirect_stdout(io.StringIO()):
    _, _, e = nb.main("Investing.com", 1)
e = e[~e.filed.between("2024-07-01", "2024-09-30")][["ticker", "filed"]]
b, spy, _ = a.run(e.copy(), "investing ex-gap", 0, 1, "2023-12-31")
r = b[("all", 63)]
o = r["2024":]
print("by year:", (1 + r).groupby(r.index.year).prod().sub(1).round(3).to_dict())
print("SPY by year:", (1 + spy).groupby(spy.index.year).prod().sub(1).round(3).to_dict())
beta = np.cov(o, spy["2024":])[0, 1] / spy["2024":].var()
print(f"2024+ beta {beta:.2f}, alpha/yr {(o - beta * spy['2024':]).mean() * 252:+.1%}, exposure {(o != 0).mean():.0%}")


def eq(s, a, b=None):                                     # equity from the close before `a` (keeps its first return)
    c = (1 + s).cumprod(); p = c.index[c.index < a]
    return c[p[-1] if len(p) else a:b]


rng = np.random.default_rng(0)
pl = []
for k in range(8):
    f = e.copy()
    f["filed"] = f.filed + pd.to_timedelta(rng.integers(-180, 180, len(f)), "D")
    with contextlib.redirect_stdout(io.StringIO()):
        bb, _, _ = a.run(f, "placebo", 0, 1, "2023-12-31")
    pl.append(stats(eq(bb[("all", 63)], "2024"))["cagr"])
print("placebo 2024+ CAGR:", np.round(pl, 3), "real", round(stats(eq(r, "2024"))["cagr"], 3))
for lv in (1.5, 2, 3):                                     # margin on the extra exposure at 6%/yr
    x = lv * r - (lv - 1) * .06 / 252
    print(f"{lv}x", {k: f"{stats(eq(x, lo, hi))['cagr']:+.1%}/{stats(eq(x, lo, hi))['sharpe']:.2f}/{stats(eq(x, lo, hi))['max_dd']:+.0%}"
                     for k, lo, hi in (("2021-23", "2021", "2023"), ("2024+", "2024", None))})
