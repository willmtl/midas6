"""Promotion news (Polygon, 2021-06+): `gnw` = a ticker's 4th+ GlobeNewswire press release within 30 days with at most 2 in
the 60 days before that window (release burst); `penny` = first PennyStocks.com article naming it after 90 days without
one. Next open, activist_13d's book/filters/grid; side 1 long, -1 short (no borrow fee). 2021-09..2023 ranks, 2024+ checks.
  deck-stack exec backend -- python -m engine.experiments.news_pr_burst [gnw|penny] [side]"""
import sys
import pandas as pd
from engine.experiments.news_sent import month
from engine.experiments import activist_13d


def main(kind="gnw", side=1, cut="2023-12-31"):
    n = pd.concat([month(str(m)) for m in pd.period_range("2021-06", pd.Timestamp.today().to_period("M") - 1, freq="M")], ignore_index=True)
    n = n[n.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False) & n.pub.eq("GlobeNewswire Inc." if kind == "gnw" else "PennyStocks")]
    t = pd.to_datetime(n.t, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    n = n.assign(filed=(t - pd.Timedelta(hours=9, minutes=25)).dt.normalize()).drop_duplicates(["ticker", "title"]).sort_values("filed")
    out = []
    for tk, g in n.groupby("ticker"):
        d, last = g.filed.values, None
        for j, x in enumerate(d):
            x = pd.Timestamp(x)
            if kind == "gnw":
                w30 = ((d > x - pd.Timedelta(days=30)) & (d <= x)).sum()
                pre = ((d > x - pd.Timedelta(days=90)) & (d <= x - pd.Timedelta(days=30))).sum()
                hit = w30 >= 4 and pre <= 2 and x - pd.Timedelta(days=90) >= pd.Timestamp("2021-06-01")
            else:
                hit = (j == 0 and x >= pd.Timestamp("2021-09-01")) or (j > 0 and (x - pd.Timestamp(d[j - 1])).days > 90)
            if hit and (last is None or (x - last).days > 90):
                out.append((tk, x))
                last = x
    e = pd.DataFrame(out, columns=["ticker", "filed"])
    activist_13d.main(f"{kind} burst", 0, side, cut, e)


if __name__ == "__main__":
    main(*sys.argv[1:])
