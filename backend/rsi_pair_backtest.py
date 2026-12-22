"""
Asset RSI vs SPY RSI only (RSI 14 of ohlc4, Wilder, as in the DD Fast/Slow Pine). Per ticker on its own calendar,
SPY carried onto it; entry and exit at the signal-bar close.
  rs-cross : BUY asset RSI crosses above SPY RSI; SELL it crosses back below
  dip      : BUY asset RSI crosses up through 30 while SPY RSI > 50; SELL asset RSI crosses above 50
Universe: today's names + delisted names (rank_rotation_backtest.delisted_pool); names with a 1-day move > x2.5 or
< x0.4 are skipped (unadjusted splits in delisted data). Filters at entry: price >= 3, 20d $vol >= 5e6.
Open trades are marked at the last close.

Run:  deck-stack exec backend -- python -u rsi_pair_backtest.py
"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from seq_fundamental_study import build_universe, load_candles
from dd_fastslow_backtest import wilder_rsi, ohlc4, cross
from rank_rotation_backtest import delisted_pool

START = pd.Timestamp(os.environ.get("START_DATE", "2016-01-01"))
MIN_PRICE, MIN_DVOL, LEN = 3.0, 5e6, 14
HZ = [21, 63]


def trips(buy, sell):
    """Bar indexes [(entry, exit or -1)]; a sell on the entry bar is ignored."""
    out, e = [], None
    for i in range(len(buy)):
        if e is None and buy[i]:
            e = i
        elif e is not None and sell[i]:
            out.append((e, i)); e = None
    return out + ([(e, -1)] if e is not None else [])


def main():
    tks = sorted(set(build_universe()) | set(delisted_pool()))
    print(f"loading candles: {len(tks)} names + SPY ...", flush=True)
    cds = load_candles(tks + ["SPY"])
    spy = cds.pop("SPY")
    ref = pd.DataFrame(dict(srsi=wilder_rsi(ohlc4(spy), LEN), spy=spy["Close"]))
    rows, mkt_days = [], 0
    for tk, df in cds.items():
        df = df[df["Close"] > 0]
        c = df["Close"]
        r1 = c / c.shift(1)
        if len(df) < 100 or ((r1 > 2.5) | (r1 < 0.4)).any():
            continue
        idx, n = df.index, len(df)
        rsi = wilder_rsi(ohlc4(df), LEN).to_numpy(float)
        sr, sp = (ref.reindex(idx, method="ffill")[k].to_numpy(float) for k in ("srsi", "spy"))
        cl = c.to_numpy(float)
        # delisted (last bar >5 SPY sessions before the data end): +h horizons past the last bar exit at the last close
        # (SPY over the same window) instead of going NaN; horizons past the global data end stay NaN
        dead = int(spy.index.searchsorted(idx[-1])) < len(spy) - 5
        fx = lambda ei, h: (ei + h if ei + h < n else n - 1 if dead and int(spy.index.searchsorted(idx[ei])) + h < len(spy)
                            else None)
        dvol = (c * df["Volume"]).rolling(20).mean().to_numpy(float)
        thirty, fifty = np.full(n, 30.0), np.full(n, 50.0)
        rules = {"rs-cross": (cross(rsi, sr), cross(sr, rsi)),
                 "dip": (cross(rsi, thirty) & (sr > 50), cross(rsi, fifty))}
        for name, (b, s) in rules.items():
            for ei, xi in trips(b, s):
                if idx[ei] < START or cl[ei] < MIN_PRICE or not dvol[ei] >= MIN_DVOL:
                    continue
                end = xi if xi >= 0 else n - 1
                if end == ei:
                    continue
                rows.append(dict(v=name, tk=tk, date=idx[ei], hold=end - ei, open=xi < 0,
                                 rt=(cl[end] / cl[ei] - 1) * 100, exs=(cl[end] / cl[ei] - sp[end] / sp[ei]) * 100,
                                 **{f"f{h}": (cl[x] / cl[ei] - sp[x] / sp[ei]) * 100 if (x := fx(ei, h)) is not None else np.nan
                                    for h in HZ}))

    t = pd.DataFrame(rows)
    yrs = (t.date.max() - START).days / 365.25
    print(f"\n{START.date()}..{t.date.max().date()}  names traded {t.tk.nunique()}")
    print(f"{'rule':<10}{'trades/yr':>10}{'mean%':>8}{'med%':>8}{'win%':>6}{'vsSPY%':>8}{'vsSPY/day bp':>13}"
          f"{'hold d':>7}" + "".join(f"{f'+{h}d vsSPY mean/med/win':>28}" for h in HZ))
    for name, g in t.groupby("v", sort=False):
        print(f"{name:<10}{len(g) / yrs:>10.0f}{g.rt.mean():>+8.2f}{g.rt.median():>+8.2f}{(g.rt > 0).mean() * 100:>6.0f}"
              f"{g.exs.mean():>+8.2f}{g.exs.sum() / g.hold.sum() * 100:>+13.1f}{g.hold.median():>7.0f}"
              + "".join(f"{g[f'f{h}'].mean():>+12.2f}{g[f'f{h}'].median():>+8.2f}{(g[f'f{h}'] > 0).mean() * 100:>7.0f}%"
                        for h in HZ))
    print("\nby year, mean excess vs SPY per trade %:")
    print(t.assign(y=t.date.dt.year).pivot_table(index="y", columns="v", values="exs", aggfunc="mean").round(2).to_string())


if __name__ == "__main__":
    main()
