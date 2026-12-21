"""
Weekly Sortino-RSI cross: on weekly (Friday) bars, RSI(14) of the rolling Sortino(14); buy when the RSI crosses
above its EMA(14), sell when it crosses back below. Long only, one position per ticker, trades at the weekly close.

Sortino smoothed SMA(14) before the RSI (as in the TV indicator). Mean-reversion reading (buy only after RSI < 20)
lost to buy-and-hold (commit 16a24ff); variants here read the RSI as a trend/momentum signal instead, some gated
by price above its 40-week SMA. "px>40w only" is the plain price-trend reference.
Per-ticker strategy CAGR (in market only while held, flat = 0%) vs buy-and-hold of that ticker, from START.

Run:  deck-stack exec backend -- python -u weekly_sortino_rsi_cross.py
"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from seq_fundamental_study import build_universe, load_candles
from sortino_dd_scanner import wilder_rsi, ema
from dd_fastslow_backtest import cross, RF

START = pd.Timestamp(os.environ.get("START_DATE", "2016-01-01"))
MIN_PRICE, MIN_DVOL = 3.0, 5e6
WIN = RSI_N = MA_N = 14
WARM = 60                       # weeks
HZ = [4, 13]                    # weeks
SMOOTH, TREND_W = 14, 40          # Sortino smoothing (as in the TV indicator); price trend SMA in weeks
# name -> (buy, sell) bool arrays from x: rv/mv = RSI and its EMA, up/dn = their crosses, c = close, sma = 40w SMA
VARIANTS = {
    "cross (base)": lambda x: (x["up"], x["dn"]),
    "cross while RSI>50": lambda x: (x["up"] & (x["rv"] > 50), x["dn"]),
    "RSI x 50": lambda x: (cross(x["rv"], x["l50"]), cross(x["l50"], x["rv"])),
    "RSI x 70, out < EMA": lambda x: (cross(x["rv"], x["l70"]), x["dn"]),
    "cross + px>40w": lambda x: (x["up"] & (x["c"] > x["sma"]), x["dn"] | (x["c"] < x["sma"])),
    "RSI>50 & px>40w": lambda x: (((x["rv"] > 50) & (x["c"] > x["sma"])), ~((x["rv"] > 50) & (x["c"] > x["sma"]))),
    "px>40w only": lambda x: (x["c"] > x["sma"], x["c"] < x["sma"]),
}


def weekly(df):
    w = df.resample("W-FRI").agg({"Close": "last", "Volume": "sum"}).dropna()
    w = w[w.index <= df.index[-1] + pd.Timedelta(days=1)] if len(df) else w   # drop a partial last week (data ends mid-week; Thu+holiday Fri kept)
    return w[w["Close"] > 0]


def sortino_w(c):
    r = c.pct_change()
    dsd = r.clip(upper=0.0).rolling(WIN).std(ddof=0)
    return (r.rolling(WIN).mean() - ((1.0 + RF) ** (1.0 / 52.0) - 1.0)) / dsd.replace(0.0, np.nan)


def trades(up, dn, n):
    out, entry = [], None
    for i in range(WARM, n):
        if entry is None and up[i]:
            entry = i
        elif entry is not None and dn[i]:
            out.append((entry, i)); entry = None
    if entry is not None:
        out.append((entry, -1))
    return out


def mdd(eq):
    return (eq / np.maximum.accumulate(eq) - 1).min() * 100


def cagr(eq, yrs):
    return (eq ** (1 / yrs) - 1) * 100


def main():
    tks = build_universe()
    print(f"loading candles: {len(tks)} names + SPY ...", flush=True)
    cds = load_candles(tks + ["SPY"])
    spy = weekly(cds.pop("SPY"))["Close"]
    rows, per = [], []
    for tk, df in cds.items():
        w = weekly(df[df["Close"] > 0])
        if len(w) < WARM + 20:
            continue
        c, idx, n = w["Close"], w.index, len(w)
        cl, sp = c.to_numpy(float), spy.reindex(idx, method="ffill").to_numpy(float)
        dvol = (c * w["Volume"] / 5).rolling(4).mean().to_numpy(float)   # avg daily $vol over 4 weeks
        s = sortino_w(c).ffill().fillna(0.0)
        r = c.pct_change().fillna(0.0)
        live = idx >= START
        rsi = wilder_rsi(s.rolling(SMOOTH).mean(), RSI_N)
        rv, mv = rsi.to_numpy(float), ema(rsi, MA_N).to_numpy(float)
        x = dict(rv=rv, mv=mv, up=cross(rv, mv), dn=cross(mv, rv), c=cl, sma=c.rolling(TREND_W).mean().to_numpy(float),
                 l50=np.full(n, 50.0), l70=np.full(n, 70.0))
        for name, rule in VARIANTS.items():
            held = np.zeros(n, bool)
            for ei, xi in trades(*rule(x), n):
                end = xi if xi >= 0 else n - 1
                held[ei + 1:end + 1] = True
                if idx[ei] < START or cl[ei] < MIN_PRICE or not dvol[ei] >= MIN_DVOL or end == ei:
                    continue
                rows.append(dict(v=name, tk=tk, date=idx[ei], hold=end - ei, open=xi < 0,
                                 rt=(cl[end] / cl[ei] - 1) * 100, exs=(cl[end] / cl[ei] - sp[end] / sp[ei]) * 100,
                                 **{f"f{h}": (cl[ei + h] / cl[ei] - sp[ei + h] / sp[ei]) * 100 if ei + h < n else np.nan
                                    for h in HZ}))
            if live.sum() >= 104 and cl[live][0] >= MIN_PRICE:    # 2y+ in window
                yrs = live.sum() / 52.0
                b0 = max(int(live.argmax()) - 1, 0)       # prior week close: strategy seq includes the first live week's return
                seq = (1 + r[live].where(held[live], 0.0)).cumprod()
                per.append(dict(v=name, tk=tk, strat=cagr(seq.iloc[-1], yrs), bh=cagr(cl[-1] / cl[b0], yrs),
                                tim=held[live].mean() * 100, sdd=mdd(np.r_[1.0, seq.to_numpy()]), bdd=mdd(cl[b0:])))

    t, p = pd.DataFrame(rows), pd.DataFrame(per)
    yrs = (t.date.max() - START).days / 365.25
    sl = spy.iloc[max(int(spy.index.searchsorted(START)) - 1, 0):]   # base = last close before START
    print(f"\n{START.date()}..{t.date.max().date()}  weekly bars  Sortino({WIN}) SMA({SMOOTH}) -> RSI({RSI_N}) x EMA({MA_N})"
          f"  SPY CAGR {cagr(sl.iloc[-1] / sl.iloc[0], (len(sl) - 1) / 52.0):+.1f}%")
    for name in VARIANTS:
        g, q = t[t.v == name], p[p.v == name]
        print(f"\n=== {name} ===  trades {len(g)} ({len(g) / yrs:.0f}/yr)  names {g.tk.nunique()}  open {g.open.sum()}")
        print(f"  {'n':>6}{'mean%':>8}{'med%':>8}{'win%':>6}{'vsSPY%':>8}{'vsSPYmed':>9}{'hold w':>7}{'worst%':>8}")
        print(f"  {len(g):>6}{g.rt.mean():>+8.2f}{g.rt.median():>+8.2f}{(g.rt > 0).mean() * 100:>6.0f}"
              f"{g.exs.mean():>+8.2f}{g.exs.median():>+9.2f}{g.hold.median():>7.0f}{g.rt.min():>+8.1f}")
        print("  fixed-horizon excess vs SPY: " + "   ".join(
            f"+{h}w mean {g[f'f{h}'].mean():+.2f}% med {g[f'f{h}'].median():+.2f}% win {(g[f'f{h}'] > 0).mean() * 100:.0f}%"
            for h in HZ))
        print(f"  per ticker ({len(q)}): strategy CAGR med {q.strat.median():+.1f}%  buy&hold med {q.bh.median():+.1f}%"
              f"  strategy beats B&H {(q.strat > q.bh).mean() * 100:.0f}%  time in market med {q.tim.median():.0f}%")
        print(f"    max drawdown med: strategy {q.sdd.median():.0f}%  buy&hold {q.bdd.median():.0f}%"
              f"   CAGR/|maxDD| med: strategy {(q.strat / -q.sdd).median():.2f}  buy&hold {(q.bh / -q.bdd).median():.2f}")


if __name__ == "__main__":
    main()
