"""2026-12-24: the live weekly double calendar (0.15-delta ~7d short put + call, same strikes ~30d long, closed at the short
expiry, opened only when VIX closed > 13 the day before) on small-cap ETFs (tickers as arguments, default IWM XBI), standalone.
Copy of dcal_1530.py with the ticker as a parameter: pass 1 at 15:50 (chain_1550) gives the cycle days, pass 2 fetches the 15:30
chain on those days only and reprices (live trades the calendar at 15:30, memory d-trade-1530). Return on debit per cycle at
mid / 25% / half / natural, fees in; IS < 2024 / OOS 2024+, tails, top-5 share, per year. Then beside the live stack: 3 calendars
= 3% of stack equity debit per week, P&L booked on the exit day (shortcut: weekly booking, not daily marks, as mag7_dcal).
  deck-stack exec backend -- env PYTHONPATH=/app THREADS=1 timeout 3300 python -W ignore engine/experiments/smallcap/smallcap_dcal.py IWM XBI"""
import dataclasses
import os
import sys

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest, Config
from engine.experiments.wheel import stats
from engine.experiments.wheel_ideas_batch6 import dcal_ret, dcal_weeks

OOS, COLS, F = "2024-01-01", ["date", "expiration", "strike", "right", "bid", "ask"], 0.03
_eod = data.chain_eod
vix = pd.read_parquet(sorted((data.ROOT / "fred").glob("VIXCLS_*.parquet"))[-1]).set_index("date")["value"].ffill()
ST = pd.read_csv(data.ROOT / "stack_equity.csv", index_col=0, parse_dates=True)["A+3D take 4x, wait"]
fs = lambda e: "{cagr:6.2%} / {sharpe:5.2f} / {max_dd:7.2%}".format(**stats(e))


def row(r):
    top = r.nlargest(5).sum() / r.sum() if r.sum() > 0 else float("nan")
    return f"n {len(r):4d} mean {r.mean():+6.2%} med {r.median():+6.2%} win {(r > 0).mean():4.0%} top5/sum {top:5.0%}"


def run(tk, hhmm):
    os.environ["QUOTE"] = hhmm
    return dcal_weeks(Backtest(dataclasses.replace(Config(), universe=[tk]), "2020-03-02"), 0.15, tk)


for TK in sys.argv[1:] or ["IWM", "XBI"]:
    data.chain_eod = _eod
    a = run(TK, "15:50")
    days = sorted(set(a.index) | set(a.x))

    def day1530(d):
        df = data._cached(f"dcal_tod/{TK}/{d:%Y%m%d}_1530", lambda: data._theta_call(lambda c: data._chain_frame(c.option_history_quote(
            symbol=TK, expiration="*", date=d.date(), interval="1m", start_time="15:30:00", end_time="15:30:00")), f"1530 {TK} {d:%Y-%m-%d}"))
        return df[(df.expiration - d).dt.days <= 60].assign(date=d)[COLS]

    def chain1530(tk, year, max_dte=60):
        df = pd.concat([day1530(d) for d in days if d.year == year] or [pd.DataFrame(columns=COLS)], ignore_index=True)
        df = df.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float, "bid": float, "ask": float})
        return df[(df.expiration - df.date).dt.days <= max_dte].assign(close=lambda x: (x.bid + x.ask) / 2)

    data.chain_eod = chain1530
    b = a if os.environ.get("ONLY1550") else run(TK, "15:30")   # ONLY1550=1: no 15:30 chains (rows labelled 15:30 are 15:50)
    on = vix.reindex(pd.DatetimeIndex(b.index) - pd.Timedelta(days=1), method="ffill").values > 13    # prior close, as live
    print(f"\n#### {TK}: cycles 15:50 {len(a)}, 15:30 {len(b)}, VIX > 13 gate keeps {on.sum()}")
    for nm, df in (("15:50", a.loc[a.index.intersection(b.index)]), ("15:30", b), ("15:30 VIX>13", b[on])):
        m0 = df.Pmid.str[0] + df.Cmid.str[0]
        en = (df.Pnat.str[0] + df.Cnat.str[0] - m0) / m0
        ex = (df.Pmid.str[1] + df.Cmid.str[1] - df.Pnat.str[1] - df.Cnat.str[1]) / m0
        print(f"\n== {TK} {nm}  cost vs mid, % of debit: entry mean {en.mean():.1%} med {en.median():.1%} | exit mean {ex.mean():.1%} med {ex.median():.1%}")
        for phi in (0, 0.25, 0.5, 1):
            r = dcal_ret(df, phi)
            print(f"phi {phi:<4} all {row(r)}\n{'':9}IS  {row(r[r.index < OOS])}\n{'':9}OOS {row(r[r.index >= OOS])}")
            print(f"{'':9}worst 5 {' '.join(f'{v:+.0%}' for v in r.nsmallest(5))}; best 5 {' '.join(f'{v:+.0%}' for v in r.nlargest(5))}; "
                  f"sum without top 5 {r.sum() - r.nlargest(5).sum():+.2f}")
            if nm == "15:30 VIX>13" and phi in (0.25, 0.5):
                for y, ry in r.groupby(r.index.year):
                    print(f"{'':9}{y} {row(ry)}")
    g = b[on]
    for phi in (0.25, 0.5):
        r = dcal_ret(g, phi)
        bk = pd.Series(0.0, ST.index)
        for d, x in zip(r.index, g.x):
            if x in bk.index and d in ST.index:
                bk[x] += F * ST[d] * r[d]
        alone = 1e6 + bk.cumsum() * 1e6 / ST.iloc[0]               # the calendar on its own, 3%/wk of a flat 1M book (rest idle)
        mix = ST.iloc[0] * (1 + ST.pct_change().fillna(0) + bk / ST.shift().bfill()).cumprod()
        wk = lambda e: e.resample("W-FRI").last().pct_change().dropna()
        c = wk(alone).corr(wk(ST))
        print(f"\n-- {TK} beside the stack, fill phi {phi}: corr (weekly) {c:+.2f}")
        for lab, s in (("all", slice(None)), ("IS", slice(None, "2023-12-31")), ("OOS", slice("2024-01-01", None))):
            print(f"   {lab:4s} stack {fs(ST[s])} | stack + 3 {TK} calendars {fs(mix[s])} | {TK} calendars alone 3%/wk {fs(alone[s])}")
