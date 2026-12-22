"""First news coverage after silence: a ticker named in a Polygon article (2021-06+) with no article naming it in the
prior 90 days; long (or `news_first -1` short) at the next session's open, activist_13d's book, filters and grid.
Events from 2021-09 (90 days of history); 2021-09..2023 ranks the cells, 2024+ is the check.
  deck-stack exec backend -- python -m engine.experiments.news_first"""
import sys
import pandas as pd
from engine.experiments.news_sent import month
from engine.experiments import activist_13d


def main(side=1):
    n = pd.concat([month(str(m)) for m in pd.period_range("2021-06", pd.Timestamp.today().to_period("M") - 1, freq="M")], ignore_index=True)
    n = n[n.ticker.str.fullmatch(r"[A-Z]{1,5}", na=False)]
    t = pd.to_datetime(n.t, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    # the run trades the first session after `filed`: before 09:25 on day D that is D's open, later on D the next one
    n = n.assign(filed=(t - pd.Timedelta(hours=9, minutes=25)).dt.normalize()).sort_values("filed")
    d = n.drop_duplicates(["ticker", "filed"])[["ticker", "filed"]]
    gap = d.groupby("ticker").filed.diff().dt.days
    e = d[(gap.isna() | (gap > 90)) & (d.filed >= "2021-09-01")]
    activist_13d.main("first news after 90d", 0, side, "2023-12-31", e)


if __name__ == "__main__":
    main(*sys.argv[1:])
