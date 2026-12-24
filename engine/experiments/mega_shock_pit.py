"""mega_shock_followup part 1 without survivorship: each month the universe is the top N stocks (EODHD has earnings:
no ETFs) by mean dollar volume over the prior 63 sessions in Polygon's whole-market grouped days, not today's 21 names.
Dollar volume is a proxy for size (2021 meme names can enter). Grouped days start 2017.
  deck-stack exec backend -- python -m engine.experiments.mega_shock_pit [N ...]"""
import glob
import sys

import pandas as pd

from engine import data
from engine.experiments.mega_shock_followup import book, stock_test, tstat
from engine.experiments.mega_shock_qqq import returns

CAND = 100   # per month, names ranked by dollar volume before the ETF / no-earnings filter


def grouped():
    fs = sorted(glob.glob(str(data.ROOT / "grouped" / "*.parquet")))
    out = []
    for f in fs:
        g = pd.read_parquet(f, columns=["ticker", "close", "volume"])
        if len(g) < 3000:   # holiday stub file
            continue
        g = g[g.ticker.str.fullmatch(r"[A-Z]{1,5}") & (g.close >= 10)].assign(dv=lambda d: d.close * d.volume)
        out.append(g.nlargest(1500, "dv").assign(date=pd.Timestamp(f[-18:-8])))
    g = pd.concat(out)
    return g.pivot(index="date", columns="ticker", values="close"), g.pivot(index="date", columns="ticker", values="dv")


def has_earnings(k, cache={}):
    if k not in cache:
        try:
            cache[k] = len(data.earnings(k)) >= 4
        except Exception:   # EODHD error / unknown symbol: treated as not a stock
            cache[k] = False
    return cache[k]


def main():
    ns = [int(x) for x in sys.argv[1:]] or [30, 50]
    close, dv = grouped()
    adv = dv.fillna(0).rolling(63, min_periods=40).mean()
    month_end = adv.groupby(adv.index.to_period("M")).tail(1)
    picks = {}   # month -> ranked eligible names as of the prior month end
    for d, row in month_end.iloc[:-1].iterrows():
        picks[(d.to_period("M") + 1)] = [k for k in row.nlargest(CAND).index if row[k] > 0 and has_earnings(k)]
    names = sorted({k for v in picks.values() for k in v[:max(ns)]})
    q = close["QQQ"].dropna()
    q, r, earn = returns(q, close[names])
    per = r.index.to_period("M")
    print(f"PIT universe {q.index[0].date()}..{q.index[-1].date()}  names ever in top {max(ns)}: {len(names)}")
    for n in ns:
        member = pd.DataFrame(False, index=r.index, columns=names)
        for m, ks in picks.items():
            member.loc[per == m, ks[:n]] = True
        print(f"\n===== top {n} by dollar volume (point in time) =====")
        ev = stock_test(q, r, earn, member)
        ue = ev[(ev.move > 0) & ev.earn].dropna(subset=["x20"])
        # no overlap: average the events in each 20-session calendar block, t over blocks
        blk = ue.groupby(r.index.get_indexer(ue.date) // 20).x20.mean()
        for lab, b in (("all", blk), ("-2022", blk[blk.index < r.index.get_loc(r.index[r.index.year <= 2022][-1]) // 20]),
                       ("2023+", blk[blk.index >= r.index.get_loc(r.index[r.index.year >= 2023][0]) // 20])):
            print(f"  up earnings x20, 20-session blocks {lab:6s} n {len(b):3d}  {b.mean()*100:+5.2f} (t {tstat(b):+4.1f})"
                  f"  win {(b > 0).mean()*100:3.0f}%  median {b.median()*100:+5.2f}")
        print("  book, hold 20:")
        book(q, r, ue, hold=20)


if __name__ == "__main__":
    main()
