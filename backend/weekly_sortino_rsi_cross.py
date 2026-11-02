"""
Weekly Sortino-RSI cross: on weekly (Friday) bars, RSI(14) of the rolling Sortino(14); buy when the RSI crosses
above its EMA(14), sell when it crosses back below. Long only, one position per ticker, trades at the weekly close.

Variants: "smoothed" = Sortino smoothed SMA(14) before the RSI (as in the TV indicator); "os<20 armed" also needs the
RSI to have dipped under 20 since the last exit, "os<20 at cross" needs it under 20 on the cross bar.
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
OS = 20.0                       # oversold level on the Sortino RSI
# (smoothing, oversold rule): None = any up-cross, "armed" = RSI dipped < OS since the last exit, "at" = up-cross while RSI < OS
VARIANTS = {"smoothed": (14, None), "smoothed os<20 armed": (14, "armed"), "smoothed os<20 at cross": (14, "at")}


def weekly(df):
    w = df.resample("W-FRI").agg({"Close": "last", "Volume": "sum"}).dropna()
    return w[w["Close"] > 0]


def sortino_w(c):
    r = c.pct_change()
    dsd = r.clip(upper=0.0).rolling(WIN).std(ddof=0)
    return (r.rolling(WIN).mean() - ((1.0 + RF) ** (1.0 / 52.0) - 1.0)) / dsd.replace(0.0, np.nan)


def trades(up, dn, n, rv, os):
    out, entry, armed = [], None, False
    for i in range(WARM, n):
        armed = armed or (entry is None and rv[i] < OS)
        if entry is None and up[i] and (os is None or (os == "armed" and armed) or (os == "at" and rv[i] < OS)):
            armed = False
            entry = i
        elif entry is not None and dn[i]:
            out.append((entry, i)); entry = None
    if entry is not None:
        out.append((entry, -1))
    return out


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
        for name, (sm, os_rule) in VARIANTS.items():
            rsi = wilder_rsi(s.rolling(sm).mean() if sm else s, RSI_N)
            ma = ema(rsi, MA_N)
            rv, mv = rsi.to_numpy(float), ma.to_numpy(float)
            held = np.zeros(n, bool)
            for ei, xi in trades(cross(rv, mv), cross(mv, rv), n, rv, os_rule):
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
                per.append(dict(v=name, tk=tk, strat=cagr((1 + r[live].where(held[live], 0.0)).prod(), yrs),
                                bh=cagr(cl[-1] / cl[live][0], yrs), tim=held[live].mean() * 100))

    t, p = pd.DataFrame(rows), pd.DataFrame(per)
    yrs = (t.date.max() - START).days / 365.25
    sl = spy[spy.index >= START]
    print(f"\n{START.date()}..{t.date.max().date()}  weekly bars  Sortino({WIN}) -> RSI({RSI_N}) x EMA({MA_N})"
          f"  SPY CAGR {cagr(sl.iloc[-1] / sl.iloc[0], len(sl) / 52.0):+.1f}%")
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


if __name__ == "__main__":
    main()
