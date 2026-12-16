"""Selling the final wheel's options after 16:00 ET (QQQ options trade to 16:15). For every option the final wheel sells
(next-day expiry or later, so never the expiring contract), compare at the same contract:
  15:45 and 16:00 NBBO bid/mid (ThetaData 5-minute chains; the 16:00 mark is the last quote of the session)
  16:00-16:15 prints (Polygon 1-minute trade aggregates; Polygon gives no quotes on this plan, so no post-close bid)
Prices are delta-adjusted to the 16:00 QQQ price (Polygon QQQ minute bars incl. extended hours; delta from the EOD
surface). A resting sell limit at the 16:00 mid counts as filled after 16:00 if a later print's adjusted price
reaches it (a print at or above the limit, quote-through proxy: a print can be a sale at the bid, so this is
generous). Edge = adjusted price after 16:00 minus the 16:00 mid, as % of premium.
  deck-stack exec backend -- python -W ignore -m engine.experiments.wheel_after_close
"""
import urllib.error

import numpy as np
import pandas as pd

from engine import data
from engine.experiments import wheel_batch4 as B


def minutes(sym, day):
    def build():
        try:
            r = data._polygon(f"/v2/aggs/ticker/{sym}/range/1/minute/{day}/{day}", adjusted="false", limit=50000)
        except urllib.error.HTTPError:                       # 403: outside the plan's minute history
            r = []
        if not r:
            return pd.DataFrame(columns=["c", "v", "vw"])
        df = pd.DataFrame(r)
        df.index = pd.to_datetime(df["t"], unit="ms", utc=True).dt.tz_convert("America/New_York")
        return df[["c", "v", "vw"]]
    df = data._cached(f"min1/{sym.replace(':', '_')}/{day}", build)
    return df if len(df) else df.set_axis(pd.DatetimeIndex([], tz="America/New_York"))


def last(df, a, b):
    g = df.between_time(a, b)
    return g.c.iloc[-1] if len(g) else np.nan


def main():
    e, log = B.run()
    rows = []
    for l in log:
        if l[1] not in ("sold P", "sold C"):
            continue
        f, right, k, E = l[0], l[1][-1], l[2], pd.Timestamp(l[4])
        day = f"{f:%Y-%m-%d}"
        fn = data.ROOT / "chain5m" / "QQQ" / f"{f:%Y%m%d}_{E:%Y%m%d}.parquet"
        if not fn.exists() or E <= f:
            continue
        c = pd.read_parquet(fn)
        c = c[(c.right == right) & (c.strike == k) & (c.bid > 0)]
        c = c.set_index(c.timestamp.dt.strftime("%H:%M"))
        if "15:45" not in c.index or "16:00" not in c.index:
            continue
        s = B.T.surface(f, right, B.bt.rate.get(f, 0))
        s = s[(s.strike == k) & (s.expiration == E)] if s is not None else []
        if not len(s):
            continue
        dl = s.delta.iloc[0]
        sym = f"O:QQQ{E:%y%m%d}{right}{int(round(k * 1000)):08d}"
        o, q = minutes(sym, day), minutes("QQQ", day)
        if q.empty or o.empty and day < "2022":
            continue
        s1545, s1600 = last(q, "15:40", "15:44"), last(q, "15:55", "15:59")
        post = o.between_time("16:00", "16:15")
        qpost = q.between_time("16:00", "16:15").c.reindex(post.index, method="ffill")
        adj = post.c - dl * (qpost - s1600)                  # option print moved back to the 16:00 QQQ price
        b45, m45 = c.loc["15:45", "bid"], (c.loc["15:45", "bid"] + c.loc["15:45", "ask"]) / 2
        b60, m60 = c.loc["16:00", "bid"], (c.loc["16:00", "bid"] + c.loc["16:00", "ask"]) / 2
        a45 = dl * (s1600 - s1545)                           # 15:45 quote moved to the 16:00 QQQ price
        rows.append(dict(f=f, right=right, m60=m60, b60=b60, b45=b45 + a45, m45=m45 + a45, spr45=c.loc["15:45", "ask"] - b45,
                         spr60=c.loc["16:00", "ask"] - b60, n_post=int((post.v > 0).sum()), vol_post=post.v.sum(),
                         post_adj=(adj * post.v).sum() / post.v.sum() if len(post) else np.nan,
                         fill_mid=bool((adj >= m60).any()), fill_bid=bool((adj >= b60).any())))
    df = pd.DataFrame(rows)
    pct = lambda x: f"{x.mean() * 100:+.2f}% (t {x.mean() / x.std() * len(x) ** .5:+.1f})"
    for r, g in df.groupby("right"):
        print(f"\n== {r}: {len(g)} sales with 15:45/16:00 chains ({g.f.min():%Y-%m} .. {g.f.max():%Y-%m}), mean 16:00 mid ${g.m60.mean():.2f}")
        print(f"  spread 15:45 ${g.spr45.mean():.3f} vs 16:00 ${g.spr60.mean():.3f}")
        print(f"  bid 15:45 vs 16:00 (delta-adj): {pct((g.b45 - g.b60) / g.m60)} of premium; mid 15:45 vs 16:00 {pct((g.m45 - g.m60) / g.m60)}")
        h = g[g.n_post > 0]
        print(f"  sales with any 16:00-16:15 print {len(h)} ({len(h) / len(g):.0%}), median volume {h.vol_post.median():.0f} contracts")
        print(f"  post-close VWAP (delta-adj) vs 16:00 mid {pct((h.post_adj - h.m60) / h.m60)}, vs 16:00 bid {pct((h.post_adj - h.b60) / h.m60)}")
        print(f"  limit at 16:00 mid filled after close {g.fill_mid.mean():.0%}; at 16:00 bid {g.fill_bid.mean():.0%}")
        for y, z in g.groupby(g.f.dt.year):
            hz = z[z.n_post > 0]
            print(f"    {y}: n {len(z)} print rate {len(hz) / len(z):.0%} vwap-mid {((hz.post_adj - hz.m60) / hz.m60).mean() * 100:+.2f}%")


if __name__ == "__main__":
    main()
