#!/usr/bin/env python3
"""BUY ON A QUIET DAY AFTER A STORM (user: "what if we buy on those high iv low move day", e.g. NVDA 2026-12-08:
-0.8% after -15/+27/-8/-6%). No daily IV history (OPRA cache is monthly), so the storm is price-based:
storm = rv10 (to yesterday) >= 1.5x rv252. Quiet = |today| < 1%. Forward 5/21/63d return minus SPY, per signal:
quiet storm day | any storm day | all days. One entry per name per 21 days (first signal), 2010+.
Optionable universe = names in the OPRA cache.
Run:  deck-stack exec celery-worker -- env OPRA_DIR=/app/.opra_all python -u /app/cc_quietday_study.py
"""
import os, sys
sys.path.insert(0, "/app")
import numpy as np, pandas as pd
from cc_top20_study import OPRA_DIR
from core.models import Candle

HS = (5, 21, 63)


def main():
    tks = sorted(f[:-6] for f in os.listdir(OPRA_DIR) if f.endswith(".jsonl"))
    px = pd.DataFrame.from_records(list(Candle.objects.filter(ticker__in=tks + ["SPY"], interval="1d", date__gte="2009-01-01")
                                        .values_list("ticker", "date", "close")), columns=["tk", "date", "close"])
    px = px.pivot(index="date", columns="tk", values="close").sort_index().astype(float)
    lr = np.log(px).diff()
    rv10 = lr.rolling(10).std().shift(1) * np.sqrt(252)
    rv252 = lr.rolling(252).std().shift(1) * np.sqrt(252)
    since = pd.Series(px.index >= pd.Timestamp("2010-01-01").date(), index=px.index)
    storm = (rv10 >= 1.5 * rv252).mul(since, axis=0)
    quiet = storm & (lr.abs() < 0.01)
    fwd = {h: (px.shift(-h) / px - 1).clip(upper=2).sub(px.SPY.shift(-h) / px.SPY - 1, axis=0) for h in HS}   # cap: bad prints (+10000%) swamp means
    dd = px / px.rolling(252).max() - 1

    def first_per_21(mask):                              # one entry per name per 21 trading days
        m = mask.to_numpy().copy()
        for j in range(m.shape[1]):
            last = -99
            for i in np.flatnonzero(m[:, j]):
                if i - last < 21:
                    m[i, j] = False
                else:
                    last = i
        return pd.DataFrame(m, index=mask.index, columns=mask.columns)

    for name, mask in (("quiet storm day", first_per_21(quiet.drop(columns="SPY"))),
                       ("quiet storm & dd>=30%", first_per_21((quiet & (dd <= -0.30)).drop(columns="SPY"))),
                       ("any storm day", first_per_21(storm.drop(columns="SPY"))),
                       ("all days (monthly)", first_per_21(px.drop(columns="SPY").notna().mul(since, axis=0)))):
        out = []
        for h in HS:
            v = fwd[h].drop(columns="SPY")[mask].stack().dropna()
            yr = v.groupby(pd.to_datetime(v.index.get_level_values(0)).year).mean()
            out.append(f"{h}d {100*v.mean():+5.2f}% med {100*v.median():+5.2f} win {100*(v>0).mean():3.0f}% "
                       f"yrs+ {int((yr>0).sum())}/{len(yr)}")
        print(f"{name:22s} n={int(mask.to_numpy().sum()):6d}  " + "  |  ".join(out))


if __name__ == "__main__":
    main()
