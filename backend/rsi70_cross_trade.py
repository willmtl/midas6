#!/usr/bin/env python3
"""Tradable version of rsi70_cross_big.py: buy the close of the Nth RSI(14) cross below 70 (1st..5th+ in 63 sessions),
sell the first close >= +30% (take profit), or <= -20% (stop), else at 126 sessions. Mean trade return / P(win) / P(TP)
vs 'exp' = random days (every 10th) in the same 63d-vol bin AND same trend split: all, stock above/below SMA200,
SPY above/below SMA200, before 2020 / 2020+. Stocks incl. delisted, 2014-06+, $5 / $5M floors. No costs.
Run: deck-stack exec backend -- python -u rsi70_cross_trade.py"""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from collections import defaultdict
from core.models import Candle, Sector
from engine.indicators import rsi

DVOL_FLOOR = 5e6; PRICE_FLOOR = 5.0; LOOK = 63; H = 126; TP = 0.30; SL = -0.20
BUCKETS = ["1st", "2nd", "3rd", "4th", "5th+"]
SPLITS = ["all", "stk>200", "stk<200", "spy>200", "spy<200", "<2020", "2020+"]
VBINS = np.array([0.25, 0.40, 0.60, 0.90, 1.30])     # annualized 63d vol edges

etfs = set(Sector.objects.values_list("etf", flat=True)) | {"SPY", "QQQ"}
names = sorted(t for t in set(Candle.objects.values_list("ticker", flat=True).distinct()) - etfs if "." not in t)
spy = pd.Series(dict(Candle.objects.filter(ticker="SPY", date__gte="2013-06-01").values_list("date", "close")), dtype=float).sort_index()
spy_up = (spy > spy.rolling(200).mean()).to_dict()
spy_pos = {d: i for i, d in enumerate(spy.index)}; SPY_N = len(spy)
print(f"names {len(names)}", flush=True)


def trade(p):
    """p = closes after entry / entry - 1; exit at first TP or SL close, else last."""
    hit = np.where((p >= TP) | (p <= SL))[0]
    r = p[hit[0]] if len(hit) else p[-1]
    return np.array([1.0, r, r > 0, r >= TP])


ev = defaultdict(lambda: defaultdict(lambda: np.zeros(4)))   # (bucket,split)[vbin] -> [n, sum ret, wins, tps]
ct = defaultdict(lambda: defaultdict(lambda: np.zeros(4)))   # split[vbin] -> control
for i in range(0, len(names), 300):
    rows = Candle.objects.filter(ticker__in=names[i:i + 300], date__gte="2014-06-01").values_list("ticker", "date", "close", "volume")
    df = pd.DataFrame(list(rows), columns=["ticker", "date", "close", "volume"])
    if df.empty:
        continue
    df["close"] = df["close"].astype(float); df["volume"] = df["volume"].astype(float)
    for tk, g in df.groupby("ticker", sort=False):
        g = g.sort_values("date"); c = g["close"].reset_index(drop=True)
        n = len(c); yr = np.array([d.year for d in g["date"]])
        if c.notna().sum() < 300:
            continue
        r = rsi(c, 14)
        cross = ((r.shift(1) >= 70) & (r < 70)).fillna(False).values
        nth = pd.Series(cross).astype(int).rolling(LOOK, min_periods=1).sum().values
        lv = np.log(c).diff().rolling(LOOK).std()
        vb = np.digitize((lv * np.sqrt(252)).values, VBINS); vol_ok = np.isfinite(lv.values)
        dv = (c * g["volume"].reset_index(drop=True)).rolling(20).mean().values
        above = (c > c.rolling(200).mean()).values; sma_ok = c.rolling(200).mean().notna().values
        dates = g["date"].values; cv = c.values
        # delisted (last bar >5 SPY sessions before the data end): keep entries in the last H bars and exit at the last
        # close instead of dropping them; entries whose 126-session window runs past the data end stay out
        dead = spy_pos.get(dates[-1], SPY_N) < SPY_N - 5
        for k in range(LOOK, n - 1 if dead else n - H):
            if not (cross[k] or k % 10 == 0) or cv[k] <= PRICE_FLOOR or not (dv[k] >= DVOL_FLOOR) or not vol_ok[k] or not sma_ok[k]:
                continue
            if spy_pos.get(dates[k], SPY_N) + H >= SPY_N:
                continue
            p = cv[k + 1:k + H + 1] / cv[k] - 1
            if not np.isfinite(p).all():
                continue
            row = trade(p)
            su = spy_up.get(dates[k])
            if su is None:
                continue
            sp = ["all", "stk>200" if above[k] else "stk<200", "spy>200" if su else "spy<200", "<2020" if yr[k] < 2020 else "2020+"]
            for s_ in sp:
                if k % 10 == 0:
                    ct[s_][vb[k]] += row
                if cross[k]:
                    ev[(BUCKETS[min(int(nth[k]), 5) - 1], s_)][vb[k]] += row

print(f"\n{'split':8}{'cross':7}{'n':>8}{'ret%':>7}{'exp':>7}{'diff':>7}{'win%':>7}{'exp':>7}{'TP%':>7}{'exp':>7}", flush=True)
for s_ in SPLITS:
    cr_ = {b: v[1:] / v[0] for b, v in ct[s_].items() if v[0]}
    tot = sum(ct[s_].values())
    print(f"{s_:8}{'random':7}{int(tot[0]):>8}{tot[1] / tot[0] * 100:>7.2f}{'':>14}{tot[2] / tot[0] * 100:>7.1f}{'':>7}{tot[3] / tot[0] * 100:>7.1f}")
    for b in BUCKETS:
        m = ev[(b, s_)]
        n_ = sum(v[0] for v in m.values())
        if not n_:
            continue
        a = sum(v[1:] for v in m.values()) / n_ * 100
        e = sum(v[0] * cr_.get(vb_, np.zeros(3)) for vb_, v in m.items()) / n_ * 100
        print(f"{s_:8}{b:7}{int(n_):>8}{a[0]:>7.2f}{e[0]:>7.2f}{a[0] - e[0]:>7.2f}{a[1]:>7.1f}{e[1]:>7.1f}{a[2]:>7.1f}{e[2]:>7.1f}", flush=True)
    print()
