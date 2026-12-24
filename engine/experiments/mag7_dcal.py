"""Weekly double calendar D (0.15-delta ~7d short put + call, same strikes ~30d long, all closed at the short expiry) on MSFT and the other Mag 7 (tickers as arguments, default MSFT),
2026-12-21: does the QQQ stack's D carry over to a single name held as a swing trade? Per cycle: return on debit at mid
and half way to natural, fees in; splits IS < 2024 / OOS 2024+, earnings cycles vs not, top weeks. Sleeve: 3% of equity
per week as the whole account (rest idle) and next to MSFT shares (MSFT buy-hold + D vs MSFT alone).
shortcut: weekly booking (wheel_ideas_batch6.overlay), not daily marks.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/mag7_dcal.py [AAPL NVDA ...]"""
import dataclasses
import sys

import numpy as np
import pandas as pd

from engine import data
from engine.backtest import Backtest, Config
from engine.experiments.wheel import stats
from engine.experiments.wheel_ideas_batch6 import dcal_ret, dcal_weeks, overlay

TK, F, OOS = "MSFT", 0.03, "2024-01-01"


def fred(series):
    """shortcut: FRED answers 403 from the Psychosis AI container and ThetaData's free tier has rates from 2024 only: DTB3 is
    ThetaData's 3-month T-bill 2024+, annual averages before (moves 7-30 DTE deltas by < 0.01); CPI/FX flat (unused here)."""
    if series != "DTB3":
        return pd.Series(1.0, pd.bdate_range("2015-01-01", pd.Timestamp.today()))
    import datetime as dt, os
    from engine.theta_rest import ThetaClient  # through the shared Theta Terminal: a direct login kicks its session
    r = ThetaClient(api_key=os.environ["THETADATA_API_KEY"]).interest_rate_history_eod(
        symbol="TREASURY_M3", start_date=dt.date(2024, 1, 1), end_date=dt.date.today()).to_pandas()
    old = pd.Series({pd.Timestamp(f"{y}-01-01"): v for y, v in
                     ((2019, 2.06), (2020, 0.36), (2021, 0.05), (2022, 2.02), (2023, 5.07))}).asfreq("D").ffill()
    return pd.concat([old[:"2023"], pd.Series(r.rate.values, pd.to_datetime(r.created))]).asfreq("D").ffill()


data.fred = fred
fmt = lambda e: "{cagr:7.2%} / {sharpe:5.2f} / {max_dd:7.2%}".format(**stats(e))

if __name__ == "__main__":
    for TK in sys.argv[1:] or [TK]:
        print(f"\n######## {TK}")
        bt = Backtest(dataclasses.replace(Config(), universe=[TK]), "2020-03-02")
        df = dcal_weeks(bt, 0.15, TK)
        ev = pd.to_datetime(data.earnings(TK).report_date).values
        df["earn"] = [((ev >= np.datetime64(d)) & (ev <= np.datetime64(x))).any() for d, x in zip(df.index, df.x)]
        for phi in (0.0, 0.5):
            r = dcal_ret(df, phi)
            print(f"\n== {TK} fill phi {phi} (0 = mid, 1 = natural); return on debit per cycle")
            for name, m in (("all", r.index == r.index), ("IS", r.index < OOS), ("OOS", r.index >= OOS),
                            ("earnings", df.earn.values), ("no earnings", ~df.earn.values)):
                x = r[m]
                print(f"{name:12s} n {len(x):3d} mean {x.mean():+7.1%} median {x.median():+7.1%} win {(x > 0).mean():4.0%} "
                      f"<= -50% {(x <= -0.5).mean():4.0%} worst {x.min():+6.0%} best {x.max():+6.0%}")
            top = r.sort_values(ascending=False)
            print(f"sum of all cycles {r.sum():+.2f}, top 5 {top[:5].sum():+.2f}, without top 5 {top[5:].sum():+.2f}")
            print("worst 5:", ", ".join(f"{d.date()} {v:+.0%}{' E' if df.earn[d] else ''}" for d, v in r.nsmallest(5).items()))
            cash = pd.Series(1.0, bt.sessions)
            hold = bt.t[TK].ind.adj.reindex(bt.sessions).ffill(); hold = hold / hold.iloc[0]
            noe = overlay(hold, df[~df.earn], r[~df.earn.values], F)
            for name, e in (("D alone, 3%/wk", overlay(cash, df, r, F)), (TK, hold), (f"{TK} + D 3%/wk", overlay(hold, df, r, F)),
                            (f"{TK} + D no-earn", noe)):
                e_oos = e[e.index[e.index < OOS][-1]:]              # base at the last IS close
                print(f"{name:16s} CAGR / Sharpe / DD {fmt(e)} | IS {fmt(e[:'2023'])} | OOS {fmt(e_oos)}")
