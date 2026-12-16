"""Flagship picks vs analyst rating news (Benzinga via analyst_ratings.month) in the 30 days up to the formation date:
att = upgrades + initiations at buy + target raises - downgrades - target cuts (any size). flagship_wiki.judge: month
terciles, 2016-2020 picks the veto / 2x tilt tercile, 2021+ checks. Picks with no rating news count as 0.
  deck-stack exec backend -- python -m engine.experiments.flagship_ratings"""
import numpy as np
import pandas as pd
from engine.experiments.analyst_ratings import BUY, month
from engine.experiments.flagship_wiki import judge, picks


def main():
    p, M = picks()
    b = pd.concat([month(str(m)) for m in pd.period_range("2015-10", pd.Timestamp.today().to_period("M") - 1, freq="M")], ignore_index=True)
    pt = pd.to_numeric(b.price_target, errors="coerce") - pd.to_numeric(b.previous_price_target, errors="coerce")
    b["s"] = (b.rating_action.eq("upgrades") | (b.rating_action.str.startswith("initiates") & b.rating.str.lower().isin(BUY))).astype(int) \
        - b.rating_action.eq("downgrades") + np.sign(pt.fillna(0))
    b["d"] = pd.to_datetime(b.date)
    g = dict(tuple(b[b.ticker.isin(set(p.ticker))].groupby("ticker")))
    def att(r):
        x = g.get(r.ticker)
        d = pd.Timestamp(r.date)
        return 0 if x is None else x.s[(x.d > d - pd.Timedelta(days=30)) & (x.d <= d)].sum()
    p["att"] = [att(r) for r in p.itertuples()]
    print(f"{len(p)} picks, with rating news {(p.att != 0).mean():.0%}")
    judge(p, M)


if __name__ == "__main__":
    main()
