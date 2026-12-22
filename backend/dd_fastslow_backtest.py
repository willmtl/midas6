"""
Python port of the Pine v6 "DD Downside + Sortino + Beta Fast/Slow" indicator with the user's TradingView
settings, backtested per ticker on its own calendar. Pine fires on confirmed bars, so trades are entry close
-> exit close. SPY values are carried onto each ticker's calendar (request.security gaps_off).

Variants (indicator lengths fixed to the user's settings; only the rules change):
  as-is     : user's settings (armed cross sell off, oversold memory 3, bypass at DD > 0, both Sortino filters on)
  fix-exits : as-is + armed cross sell on + hard sell exempt from the asset-RSI filter + no BUY/SELL on one bar
  dip       : fix-exits + no bypass, oversold memory 15, SPY Sortino filter off
  momo      : fix-exits + oversold requirement off
Not ported: rolling beta and drawdown percentile (display only, no rule uses them).
Open trades are marked at the last close; a delisted name's open trade at its last close (exit "delisted").

Run:  deck-stack exec backend -- python -u dd_fastslow_backtest.py
"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from seq_fundamental_study import build_universe, load_candles
from sortino_dd_scanner import wilder_rsi, ema

START = pd.Timestamp(os.environ.get("START_DATE", "2016-01-01"))
MIN_PRICE, MIN_DVOL = 3.0, 5e6
WARM = 200
HZ = [21, 63]

# --- indicator inputs (user's settings) ---
SORT_WIN = SORT_SMOOTH = SORT_RSI = SORT_EMA = 14
RF = 0.02
NRSI_LEN = NRSI_EMA = 14
ASSET_DD = (14, 14, 14, 0.10)      # return EMA, downside EMA, drawdown lookback, penalty weight (smoothing 0)
REF_DD = (14, 14, 60, 0.10)
REF_RSI_LEN = 14

BASE = dict(req_os=True, os_level=30.0, os_mem=3, bypass=True, bypass_thr=0.0, req_recovery=False,
            req_ddpos=False, blk_asset_sort=True, asset_sort_thr=0.0, blk_ref_sort=True, ref_sort_thr=0.0,
            sell_rsi_filter=True, sell_rsi_thr=50.0, dd_hard=3.0, cross_sell=False, sep=0.5,
            blk_cross_ref_rsi=True, ref_rsi_thr=50.0, hard_exempt=False, no_same_bar=False)
FIX = dict(BASE, cross_sell=True, hard_exempt=True, no_same_bar=True)
VARIANTS = {"as-is": BASE, "fix-exits": FIX,
            "dip": dict(FIX, bypass=False, os_mem=15, blk_ref_sort=False),
            "momo": dict(FIX, req_os=False)}


def dd_score(c, ret_len, down_len, dd_len, w):
    """Pine calcDDScore, smoothing 0."""
    r = c / c.shift(1) - 1.0
    risk = np.sqrt(ema(r.clip(upper=0.0) ** 2, down_len)) + (1.0 - c / c.rolling(dd_len).max()).clip(lower=0.0) * w
    return (ema(r, ret_len) / risk.replace(0.0, np.nan)).where(risk > 0, 0.0)


def sortino(c):
    """Pine calcSortino: ta.stdev is the population stdev; daily bar -> 365 bars/yr."""
    r = c.pct_change()
    dsd = r.clip(upper=0.0).rolling(SORT_WIN).std(ddof=0)
    return (r.rolling(SORT_WIN).mean() - ((1.0 + RF) ** (1.0 / 365.0) - 1.0)) / dsd.replace(0.0, np.nan)


def ohlc4(df):
    return df[["Open", "High", "Low", "Close"]].mean(axis=1)


def cross(a, b):
    """ta.crossover(a, b) on numpy arrays; na -> False."""
    x = np.zeros(len(a), bool)
    x[1:] = (a[1:] > b[1:]) & (a[:-1] <= b[:-1])
    return x


def run(p, a, n):
    """Pine section 19 for one ticker. Returns [(entry_i, exit_i or -1, exit_reason, buy_route)]."""
    trips, inpos, entry, last_os, armed, armed_bar, warn, waitn, route = [], False, None, None, False, None, False, False, None
    for i in range(WARM, n):
        dd, srsi = a["dd"][i], a["srsi"][i]
        if srsi < p["os_level"] and not inpos:
            last_os = i
        os_valid = last_os is not None and (p["os_mem"] == 0 or i - last_os <= p["os_mem"])
        byp = p["bypass"] and dd > p["bypass_thr"]
        buy = (not inpos and a["dd_up"][i] and (not p["req_os"] or byp or os_valid)
               and (not p["req_recovery"] or srsi > p["os_level"]) and (not p["req_ddpos"] or dd > 0)
               and (not p["blk_asset_sort"] or a["sort"][i] >= p["asset_sort_thr"])
               and (not p["blk_ref_sort"] or a["ref_sort"][i] >= p["ref_sort_thr"]))
        if buy:
            inpos, entry, last_os, warn, waitn, armed, armed_bar = True, i, None, False, False, False, None
            route = ("bypass" if byp and not os_valid else "oversold") if p["req_os"] else "no-os-req"
        if p["cross_sell"] and inpos and not armed and i > entry and dd - a["ref_dd"][i] >= p["sep"]:
            armed, armed_bar = True, i
        xsell = (p["cross_sell"] and inpos and armed and i > armed_bar and a["dd_dn"][i]
                 and (not p["blk_cross_ref_rsi"] or a["ref_rsi"][i] <= p["ref_rsi_thr"]))
        if inpos and a["s_dn"][i]:
            warn, waitn = True, a["nrsi"][i] > a["nrsi_ema"][i]
        if inpos and warn and waitn and a["n_dn"][i]:
            waitn = False
        if inpos and warn and a["s_up"][i]:
            warn = waitn = False
        rsi_ok = not p["sell_rsi_filter"] or a["nrsi"][i] <= p["sell_rsi_thr"]
        normal = (inpos and warn and not waitn and a["nrsi"][i] < a["nrsi_ema"][i] and dd < 0 and rsi_ok
                  and not xsell and not (p["no_same_bar"] and i == entry))
        hard = inpos and i > entry and dd >= p["dd_hard"] and (rsi_ok or p["hard_exempt"]) and not xsell
        if normal or hard or xsell:
            trips.append((entry, i, "cross" if xsell else "hard" if hard else "normal", route))
            inpos, entry, last_os, warn, waitn, armed, armed_bar = False, None, None, False, False, False, None
    if inpos:
        trips.append((entry, -1, "open", route))
    return trips


def main():
    tks = build_universe()
    print(f"loading candles: {len(tks)} names + SPY ...", flush=True)
    cds = load_candles(tks + ["SPY"])
    spy = cds.pop("SPY")
    sc = spy["Close"]
    ref = pd.DataFrame(dict(ref_dd=dd_score(sc, *REF_DD), ref_sort=sortino(sc),
                            ref_rsi=wilder_rsi(ohlc4(spy), REF_RSI_LEN), spy=sc))
    rows = []
    for tk, df in cds.items():
        df = df[df["Close"] > 0]
        if len(df) < WARM + 30:
            continue
        c, idx = df["Close"], df.index
        srsi = wilder_rsi(sortino(c).rolling(SORT_SMOOTH).mean().ffill().fillna(0.0), SORT_RSI)  # scanner's TV na-handling
        nrsi = wilder_rsi(ohlc4(df), NRSI_LEN)
        a = {k: v.to_numpy(float) for k, v in dict(
            dd=dd_score(c, *ASSET_DD), sort=sortino(c), srsi=srsi, srsi_ema=ema(srsi, SORT_EMA),
            nrsi=nrsi, nrsi_ema=ema(nrsi, NRSI_EMA)).items()}
        a.update({k: v.to_numpy(float) for k, v in ref.reindex(idx, method="ffill").items()})
        a["dd_up"], a["dd_dn"] = cross(a["dd"], a["ref_dd"]), cross(a["ref_dd"], a["dd"])
        a["s_up"], a["s_dn"] = cross(a["srsi"], a["srsi_ema"]), cross(a["srsi_ema"], a["srsi"])
        a["n_dn"] = cross(a["nrsi_ema"], a["nrsi"])
        cl, sp, n = c.to_numpy(float), a["spy"], len(c)
        dvol = (c * df["Volume"]).rolling(20).mean().to_numpy(float)
        delisted = (sc.index[-1] - idx[-1]).days > 10
        for name, p in VARIANTS.items():
            for ei, xi, why, route in run(p, a, n):
                if idx[ei] < START or cl[ei] < MIN_PRICE or not dvol[ei] >= MIN_DVOL:
                    continue
                end = xi if xi >= 0 else n - 1
                if xi < 0 and end == ei:          # opened on the last bar
                    continue
                rows.append(dict(v=name, tk=tk, date=idx[ei], route=route, hold=end - ei,
                                 why="delisted" if xi < 0 and delisted else why,
                                 rt=(cl[end] / cl[ei] - 1.0) * 100, exs=(cl[end] / cl[ei] - sp[end] / sp[ei]) * 100,
                                 **{f"f{h}": (cl[ei + h] / cl[ei] - sp[ei + h] / sp[ei]) * 100 if ei + h < n
                                    else ((cl[-1] / cl[ei] - sp[-1] / sp[ei]) * 100 if delisted else np.nan)   # delisted: exit at last close
                                    for h in HZ}))

    t = pd.DataFrame(rows)
    yrs = (t.date.max() - START).days / 365.25
    print(f"\n{START.date()}..{t.date.max().date()}  filters: price >= {MIN_PRICE}, 20d $vol >= {MIN_DVOL:.0e}")
    for name in VARIANTS:
        g = t[t.v == name]
        if g.empty:
            print(f"\n=== {name} ===  no trades"); continue
        print(f"\n=== {name} ===  trades {len(g)} ({len(g) / yrs:.0f}/yr)  names {g.tk.nunique()}  "
              f"same-bar buy+sell {(g.hold == 0).sum()}")
        print("  buy route: " + "  ".join(f"{k} {v}" for k, v in g.route.value_counts().items()))
        print(f"  {'exit':<9}{'n':>6}{'mean%':>8}{'med%':>8}{'win%':>6}{'vsSPY%':>8}{'hold d':>7}{'worst%':>8}")
        for k, s in [("ALL", g)] + list(g.groupby("why")):
            print(f"  {k:<9}{len(s):>6}{s.rt.mean():>+8.2f}{s.rt.median():>+8.2f}{(s.rt > 0).mean() * 100:>6.0f}"
                  f"{s.exs.mean():>+8.2f}{s.hold.median():>7.0f}{s.rt.min():>+8.1f}")
        print("  fixed-horizon excess vs SPY: " + "   ".join(
            f"+{h}d mean {g[f'f{h}'].mean():+.2f}% med {g[f'f{h}'].median():+.2f}% win {(g[f'f{h}'] > 0).mean() * 100:.0f}%"
            for h in HZ))


if __name__ == "__main__":
    main()
