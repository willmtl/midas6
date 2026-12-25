"""Noise-band momentum paper trade (lead #20, rule from noise_band_explore.md: band 1 sigma, 14-day lookback, hourly checks,
exit max(band, VWAP), fill at the next minute's open, flat at the close), priced on IBKR's real QQQ quotes.
For every side the rule trades it reads the fill minute's IBKR BID_ASK bar (open = time-average bid, close = time-average ask)
and charges a buy the ask, a sell the bid, against the 1m open the backtest fills at. The close exit is a market-on-close
order, charged 0. History comes from IBKR (read-only API), so this backfills months at once and extends a day per run.
Also checks the replication: daily returns from IBKR bars vs the Polygon bars the backtest used, on their overlap.
  deck-stack exec backend -- sh -c 'pip install -q --target /tmp/ib -r engine/live/requirements.txt;
    PYTHONPATH=/app:/tmp/ib python engine/experiments/noise_band_paper.py [--start 2026-06-01]' > engine/reports/noise_band_paper.txt"""
import argparse
import datetime as dt
import numpy as np
import pandas as pd
import exchange_calendars as xc
from ib_async import IB, Stock, util
from engine import data
from engine.experiments.noise_band_perfect import frame, run
from engine.experiments.vwap_fade import bars1

ap = argparse.ArgumentParser()
ap.add_argument("--start", default="2026-06-01")
ap.add_argument("--host", default="host.docker.internal")
ap.add_argument("--port", type=int, default=7496)
args = ap.parse_args()

ib = IB(); ib.connect(args.host, args.port, clientId=77, readonly=True)
qqq = Stock("QQQ", "SMART", "USD")
ib.qualifyContracts(qqq)
now = pd.Timestamp.now(tz="America/New_York")
days = xc.get_calendar("XNYS").sessions_in_range(pd.Timestamp(args.start) - pd.Timedelta(days=30), now.normalize().tz_localize(None))


def ib1m(day, what):
    def build():
        ib.sleep(1)                                                   # IBKR pacing
        b = ib.reqHistoricalData(qqq, f"{day:%Y%m%d} 16:00:00 US/Eastern", "1 D", "1 min", what, True, formatDate=2)
        df = util.df(b)
        df = None if df is None else df.to_pandas()
        if df is None:
            return pd.DataFrame(columns=["open", "high", "low", "close", "volume", "average"])
        return df.set_index(pd.to_datetime(df.date, utc=True).dt.tz_convert("America/New_York"))[["open", "high", "low", "close", "volume", "average"]]
    done = day.date() < now.date() or now.hour >= 17                  # today's bars are final only after the close
    return data._cached(f"ib1m/QQQ/{what}/{day:%Y-%m-%d}", build, final=done)


T = pd.concat([ib1m(d, "TRADES") for d in days]).astype(float)
Q = pd.concat([ib1m(d, "BID_ASK") for d in days]).astype(float)
ib.disconnect()

T = T.between_time("09:30", "15:59").rename(columns={"volume": "vol", "average": "vw"})
day = T.index.date
T["vwap"] = (T.vw * T.vol).groupby(day).cumsum() / T.vol.groupby(day).cumsum()
F = frame(T)
log = []
r0 = run(F, freq=60, cost=0., log=log)
r0 = r0[r0.index >= args.start]

Qr = Q.between_time("09:30", "15:59")
bid, ask = (Qr.pivot_table(index=Qr.index.date, columns=Qr.index.hour * 60 + Qr.index.minute - 570, values=c)
            .reindex(index=F["C"].index, columns=range(F["nb"])) for c in ("open", "close"))
rows = []
for i, m, s in log:
    d = F["C"].index[i]
    if pd.Timestamp(d) < pd.Timestamp(args.start) or not F["ok"].iloc[i]:
        continue
    if m == F["nb"]:
        rows.append((d, m, s, np.nan, np.nan, 0.))
        continue
    o, b, a = F["O1"].loc[d, m], bid.loc[d, m], ask.loc[d, m]
    rows.append((d, m, s, (a - b) / (a + b) * 1e4, ((a if s > 0 else b) / o - 1) * s * 1e4, ((a if s > 0 else b) / o - 1) * s))
S = pd.DataFrame(rows, columns=["day", "minute", "side", "half_spread_bp", "cost_vs_open_bp", "cost"])
S.to_csv("engine/reports/noise_band_paper_sides.csv", index=False)

cost = S.groupby("day").cost.sum().reindex(r0.index.date, fill_value=0.).values
rn, r1 = r0 - cost, r0 - S.groupby("day").size().reindex(r0.index.date, fill_value=0).values * 1e-4
sh = lambda x: x.mean() / x.std() * 252 ** .5 if x.std() > 0 else np.nan
iv = S[S.minute < F["nb"]]
print(f"noise-band paper trade on IBKR QQQ bars, {r0.index[0].date()} .. {r0.index[-1].date()}: {len(r0)} days, {len(S)} sides "
      f"({len(iv)} intraday, {len(S) - len(iv)} at the close)")
print(f"intraday sides: half spread bp median {iv.half_spread_bp.median():.2f} mean {iv.half_spread_bp.mean():.2f} p90 {iv.half_spread_bp.quantile(.9):.2f}; "
      f"fill vs 1m open bp median {iv.cost_vs_open_bp.median():.2f} mean {iv.cost_vs_open_bp.mean():.2f} p90 {iv.cost_vs_open_bp.quantile(.9):.2f} "
      f"(break-even 4.1 bp, backtest charged 1 bp)")
for nm, x in (("gross", r0), ("real quotes", rn), ("1 bp a side", r1)):
    print(f"  {nm}: sum {x.sum() * 100:.2f}%  Sharpe {sh(x):.2f}  without top 5 days {x.drop(x.nlargest(5).index).sum() * 100:.2f}%")
print("by month, % (gross / real quotes / sides):")
print(pd.DataFrame({"gross": r0.groupby(r0.index.to_period("M")).sum() * 100, "real": rn.groupby(rn.index.to_period("M")).sum() * 100,
                    "sides": S.groupby(pd.PeriodIndex(pd.to_datetime(S.day), freq="M")).size()}).round(2).to_string())

P = run(frame(bars1("QQQ")), freq=60, cost=0.)
j = r0.index.intersection(P.index)
print(f"replication vs Polygon bars on {len(j)} overlap days: corr {r0[j].corr(P[j]):.3f}, sum IBKR {r0[j].sum() * 100:.2f}% vs Polygon {P[j].sum() * 100:.2f}%, "
      f"days differing by > 5 bp: {((r0[j] - P[j]).abs() > 5e-4).sum()}")
