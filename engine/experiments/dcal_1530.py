"""2026-12-22: QQQ weekly double calendar D priced at 15:30 vs 15:50 on the same cycles. dcal_tod.md measured entry costs a
third at 15:30; this reruns the D backtest on 15:30 NBBO. Pass 1 at QUOTE=15:50 (cached chain_1550) gives the cycle days;
pass 2 fetches the 15:30 chain on those days only (dcal_tod cache) and reruns. Return on debit per cycle, fees in.
shortcut: the 15:30 chain holds only D's entry/exit sessions, so D can only pick the same days; fine for D, not for daily strategies.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/dcal_1530.py"""
import dataclasses
import os

import pandas as pd

from engine import data
from engine.backtest import Backtest, Config
from engine.experiments.mag7_dcal import fred
from engine.experiments.wheel_ideas_batch6 import dcal_ret, dcal_weeks

cached = sorted((data.ROOT / "fred").glob("DTB3_????????.parquet"))   # shortcut: latest real FRED copy if cached, else Theta rates
data.fred = (lambda s: pd.read_parquet(cached[-1]).set_index("date")["value"].ffill() if s == "DTB3" else fred(s)) if cached else fred
OOS, COLS = "2024-01-01", ["date", "expiration", "strike", "right", "bid", "ask"]


def row(r):
    top = r.nlargest(5).sum() / r.sum() if r.sum() > 0 else float("nan")
    return f"n {len(r):4d} mean {r.mean():+6.2%} med {r.median():+6.2%} win {(r > 0).mean():4.0%} top5/sum {top:5.0%}"


def run(hhmm):
    os.environ["QUOTE"] = hhmm
    return dcal_weeks(Backtest(dataclasses.replace(Config(), universe=["QQQ"]), "2020-03-02"), 0.15, "QQQ")


a = run("15:50")
days = sorted(set(a.index) | set(a.x))


def day1530(d):
    df = data._cached(f"dcal_tod/QQQ/{d:%Y%m%d}_1530", lambda: data._theta_call(lambda c: data._chain_frame(c.option_history_quote(
        symbol="QQQ", expiration="*", date=d.date(), interval="1m", start_time="15:30:00", end_time="15:30:00")), f"1530 {d:%Y-%m-%d}"))
    return df[(df.expiration - d).dt.days <= 60].assign(date=d)[COLS]


def chain1530(tk, year, max_dte=60):
    df = pd.concat([day1530(d) for d in days if d.year == year] or [pd.DataFrame(columns=COLS)], ignore_index=True)
    df = df.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float, "bid": float, "ask": float})
    return df[(df.expiration - df.date).dt.days <= max_dte].assign(close=lambda x: (x.bid + x.ask) / 2)


data.chain_eod = chain1530
b = run("15:30")
both = a.index.intersection(b.index)
print(f"cycles 15:50 {len(a)}, 15:30 {len(b)}, both {len(both)}")
for nm, df in (("15:50", a.loc[both]), ("15:30", b.loc[both])):
    m0 = df.Pmid.str[0] + df.Cmid.str[0]
    en = (df.Pnat.str[0] + df.Cnat.str[0] - m0) / m0
    ex = (df.Pmid.str[1] + df.Cmid.str[1] - df.Pnat.str[1] - df.Cnat.str[1]) / m0
    print(f"\n== {nm}  cost vs mid, % of debit: entry mean {en.mean():.1%} med {en.median():.1%} | exit mean {ex.mean():.1%} med {ex.median():.1%}")
    for phi in (0, 0.25, 0.5, 1):
        r = dcal_ret(df, phi)
        print(f"phi {phi:<4} all {row(r)}\n{'':9}IS  {row(r[r.index < OOS])}\n{'':9}OOS {row(r[r.index >= OOS])}")
        print(f"{'':9}worst 5 {' '.join(f'{v:+.0%}' for v in r.nsmallest(5))}; sum without top 5 {r.sum() - r.nlargest(5).sum():+.2f}")
        for y, ry in r.groupby(r.index.year):
            print(f"{'':9}{y} {row(ry)}")
