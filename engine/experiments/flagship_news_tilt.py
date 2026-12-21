"""News attention / sentiment inside the flagship's monthly picks (flagship_history.json, copied into data.ROOT/studies;
Polygon ticker news 2021-06+, cached by news_sent.month). Per pick: articles naming it and net insight sentiment
(#positive - #negative) in the 30 days up to the formation date. Does either sort pick returns within the month
(excess over the month's equal-weight basket)? Then news-timed leverage vs constant leverage.
  deck-stack exec backend -- python -m engine.experiments.flagship_news_tilt"""
import glob, json
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats

FIN = 0.06


def eq(r):   # base 1.0 a month before the first return: stats() measures from the first level, keep month one
    return pd.concat([pd.Series(1.0, [r.index[0] - pd.DateOffset(months=1)]), (1 + r).cumprod()])


def main():
    M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None and m["date"] >= "2021-07-31"]
    rows = [dict(date=pd.Timestamp(m["date"]), ticker=x["ticker"], ret=x["ret"], w=x["weight"], basket=m["basket_ret"], spy=m["spy_ret"])
            for m in M for x in m["picks"] if x.get("ret") is not None]
    p = pd.DataFrame(rows)
    n = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(str(data.ROOT / "news_tk_*.parquet")))])
    n = n[n.ticker.isin(set(p.ticker))].assign(t=lambda x: pd.to_datetime(x.t.str[:10]), s=lambda x: x.sent.map({"positive": 1, "negative": -1}).fillna(0))
    def feat(r):
        x = n[(n.ticker == r.ticker) & (n.t < r.date) & (n.t >= r.date - pd.Timedelta(days=30))]
        return len(x), x.s.sum(), (x.s < 0).sum()
    p[["arts", "net", "neg"]] = [feat(r) for r in p.itertuples()]
    p["ex"] = p.ret - p.groupby("date").ret.transform("mean")
    print(f"{len(p)} picks in {p.date.nunique()} months, {(p.arts > 0).mean():.0%} with news; median articles {p.arts.median():.0f}")
    for f in ("arts", "net", "neg"):
        q = p.groupby("date")[f].transform(lambda v: pd.qcut(v.rank(method="first"), 3, labels=False) if len(v) >= 3 else 1)
        g = p.groupby(q).ex.agg(["mean", "size", "sem"])
        print(f"{f:5} tercile mean excess vs month basket:", {int(k): f"{v:+.2%} t {v / e:+.1f} (n={s:.0f})" for k, (v, s, e) in g.iterrows()})
    # news-conditioned sizing: lever LEV x in months whose picks carry less news than the trailing 12-month median
    # (a pick-level count of 0 included), vs constant leverage at the same mean exposure; borrow FIN/yr on the excess
    b = p.groupby("date").basket.first()
    a = p.groupby("date").arts.mean()
    low = (a < a.rolling(12, min_periods=6).median().shift()).astype(float)
    for lev in (1.5, 2.0):
        L = 1 + (lev - 1) * low
        for name, l in (("news-timed", L), ("constant", pd.Series(L.mean(), index=L.index))):
            r = l * b - (l - 1) * FIN / 12
            s = stats(eq(r))
            print(f"lev {lev} {name:10} mean lev {l.mean():.2f} CAGR {s['cagr']:+.1%} Sharpe {r.mean() / r.std() * 12 ** .5:.2f} DD {s['max_dd']:+.1%}")
    # robustness: other lookbacks, and a placebo of random month sets of the same size
    x, y = b[low == 1], b[low == 0]
    print(f"low vs rest t {(x.mean() - y.mean()) / (x.var() / len(x) + y.var() / len(y)) ** .5:+.2f}")
    for w in (6, 12, 24):
        lw = (a < a.rolling(w, min_periods=min(6, w)).median().shift()).astype(float)
        print(f"lookback {w}: low {int(lw.sum())} months, basket low {b[lw == 1].mean():+.2%} vs rest {b[lw == 0].mean():+.2%}")
    rng = np.random.default_rng(0)
    gap = lambda m: b[m == 1].mean() - b[m == 0].mean()
    obs = gap(low)
    pl = [gap(pd.Series(rng.permutation(low.values), index=low.index)) for _ in range(2000)]
    print(f"placebo: spread {obs:+.2%}, p {np.mean(np.array(pl) >= obs):.3f}")
    s = stats(eq(b))
    print(f"baseline 1.0x CAGR {s['cagr']:+.1%} Sharpe {b.mean() / b.std() * 12 ** .5:.2f} DD {s['max_dd']:+.1%};"
          f" low-news months {int(low.sum())}/{len(low)}, basket mean low {b[low == 1].mean():+.2%} vs rest {b[low == 0].mean():+.2%}")


if __name__ == "__main__":
    main()
