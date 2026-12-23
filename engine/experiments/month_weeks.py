"""Week-of-month seasonality on TradingView daily bars from 2015: each month cut by trading-session rank into wk1
(sessions 1-5), wk2 (6-10), wk3 (11-15), mid (16 to the last 6) and last5 (the month's last 5 sessions), plus the
turn of the month (last session + first 3). Per bucket and month: the summed log return. Reports the mean (%),
share of months up, t-stat and the share of years whose mean was positive, for SPY and pooled over the universe
(each month the names' average). Bars: tv.bars(tk, "D") (fetch with tv/tv_fetch.js <tk> D 3000).
  deck-stack exec backend -- python -m engine.experiments.month_weeks"""
import os
import numpy as np
import pandas as pd
from engine import tv
from engine.config import UNIVERSE
from engine.run import OUT, md_table

def buckets(close, start="2015-01-01"):
    c = close[close.index.normalize() < pd.Timestamp.today().normalize()]       # drop today's partial bar
    r = np.log(c).diff()[start:].dropna()
    m = r.index.to_period("M")
    k = r.groupby(m).cumcount() + 1                                             # session rank in the month
    left = r.groupby(m).transform("size") - k                                   # sessions after this one
    b = pd.Series(np.select([left < 5, k <= 5, k <= 10, k <= 15], ["last5", "wk1", "wk2", "wk3"], "mid"), r.index)
    out = r.groupby([m, b]).sum().unstack()
    tom = (k <= 3) | (left == 0)
    month = pd.Series(np.where(left == 0, m + 1, m), r.index)                   # last session joins the next month
    out["turn(last1+first3)"] = r[tom].groupby(month[tom]).sum()
    return out[["wk1", "wk2", "wk3", "mid", "last5", "turn(last1+first3)"]].iloc[1:-1] * 100  # full months only


def stats(df):
    yrs = df.groupby(df.index.year).mean()
    return pd.DataFrame({"mean %": df.mean(), "months up": (df > 0).where(df.notna()).mean(), "t": df.mean() / df.std() * np.sqrt(df.count()),
                         "years +": (yrs > 0).mean(), "months": df.count()})


if __name__ == "__main__":
    per = {tk: buckets(tv.bars(tk, "D").close) for tk in UNIVERSE}
    pooled = pd.concat(per).groupby(level=1).mean()
    md = ["# Week-of-month returns (TradingView daily, 2015+)", "", __doc__, "",
          "## SPY", "", md_table(stats(per["SPY"]), ".2f"), "",
          f"## Universe pooled ({len(per)} names, each month the names' average)", "", md_table(stats(pooled), ".2f"), "",
          "## SPY by year (mean %)", "", md_table(per["SPY"].groupby(per["SPY"].index.year).mean(), ".2f"), ""]
    (OUT / "month_weeks").mkdir(parents=True, exist_ok=True)
    _dst = OUT / "month_weeks" / "REPORT.md"
    _tmp = _dst.with_name(_dst.name + ".tmp")
    (_tmp).write_text("\n".join(md))
    os.replace(_tmp, _dst)
    print("\n".join(md))
