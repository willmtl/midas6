"""
Price "without the 2025-26 run": per ticker, fit a log-linear trend (OLS of log close on time) on weekly closes
FIT_START..FIT_END (default 2015-01-01..2024-12-31, i.e. before the run), extrapolate it to the last bar.
  trend  : extrapolated trend price today
  gap%   : last close / trend - 1
  z      : log gap / residual std of the fit (how unusual the stretch is for that name)
  vsSPY  : gap% minus SPY's own gap% (stretch beyond the market's)
Also the plain mean: average close over the fit window, and today's distance from it.
Needs >= MIN_YEARS of fit-window history; price >= 3 and 20d $vol >= 5e6 today. Names with a 1-day move > x2.5 or
< x0.4 are skipped (unadjusted splits).

Run:  deck-stack exec backend -- python -u trend_reset_study.py      (TOP=40, FIT_START, FIT_END, CSV=path)
"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from seq_fundamental_study import build_universe, load_candles

FIT_START = pd.Timestamp(os.environ.get("FIT_START", "2015-01-01"))
FIT_END = pd.Timestamp(os.environ.get("FIT_END", "2024-12-31"))
MIN_YEARS, MIN_PRICE, MIN_DVOL = 5, 3.0, 5e6
TOP = int(os.environ.get("TOP", 40))


def trend_gap(c):
    """(trend price at last bar, log residual std, fit-window mean close) or None."""
    w = c[(c.index >= FIT_START) & (c.index <= FIT_END)].resample("W").last().dropna()
    if len(w) < MIN_YEARS * 52:
        return None
    t = (w.index - FIT_START).days.to_numpy(float) / 365.25
    b, a = np.polyfit(t, np.log(w.to_numpy(float)), 1)
    resid = np.log(w.to_numpy(float)) - (a + b * t)
    now = (c.index[-1] - FIT_START).days / 365.25
    return np.exp(a + b * now), resid.std(), w.mean(), np.expm1(b) * 100


def main():
    cds = load_candles(build_universe() + ["SPY"])
    spy = trend_gap(cds["SPY"]["Close"])
    spy_gap = (cds["SPY"]["Close"].iloc[-1] / spy[0] - 1) * 100
    rows = []
    for tk, df in cds.items():
        df = df[df["Close"] > 0]
        c = df["Close"]
        r1 = c / c.shift(1)
        if len(df) < 100 or ((r1 > 2.5) | (r1 < 0.4)).any():
            continue
        last = c.iloc[-1]
        if last < MIN_PRICE or not (c * df["Volume"]).tail(20).mean() >= MIN_DVOL:
            continue
        g = trend_gap(c)
        if g is None:
            continue
        trend, sd, mean, cagr = g
        gap = (last / trend - 1) * 100
        rows.append(dict(tk=tk, date=c.index[-1].date(), last=last, trend=trend, gap=gap,
                         z=np.log(last / trend) / sd if sd > 0 else np.nan, vsSPY=gap - spy_gap,
                         fit_cagr=cagr, mean=mean, vs_mean=(last / mean - 1) * 100,
                         run=(last / c[c.index <= FIT_END].iloc[-1] - 1) * 100))
    t = pd.DataFrame(rows).sort_values("z", ascending=False)
    print(f"fit {FIT_START.date()}..{FIT_END.date()}  names={len(t)}  SPY last={cds['SPY']['Close'].iloc[-1]:.2f} "
          f"trend={spy[0]:.2f} gap={spy_gap:+.1f}%")
    print(f"median gap {t.gap.median():+.1f}%  share above trend {(t.gap > 0).mean() * 100:.0f}%  "
          f"z>2 {(t.z > 2).mean() * 100:.0f}%")
    cols = ["tk", "last", "trend", "gap", "z", "vsSPY", "run", "fit_cagr", "mean", "vs_mean"]
    with pd.option_context("display.width", 200, "display.float_format", "{:,.1f}".format):
        print(f"\nmost stretched above trend (by z), top {TOP}:")
        print(t[cols].head(TOP).to_string(index=False))
        print(f"\nmost stretched by gap%, top {TOP}:")
        print(t.sort_values("gap", ascending=False)[cols].head(TOP).to_string(index=False))
    if os.environ.get("CSV"):
        _dst = os.environ["CSV"]
        _tmp = str(_dst) + ".tmp"
        t.to_csv(_tmp, index=False)
        os.replace(_tmp, _dst)


if __name__ == "__main__":
    main()
