"""The mix without hindsight, 2018+: swing signals (4% day playbook, MACD 6/6 -20%) on each year's point-in-time top 100
(swing_pit.py's list, DB candles, delisted names included), idle cash in a momentum book (top 2 by 126d, monthly, QQQ > 150d)
on each year's point-in-time top 10 / 20 / 50 (mom_pit.py). The Mag 7 book shows what the hindsight list adds. 0.2% swing cost."""
import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
import numpy as np, pandas as pd, yfinance as yf
from core.models import Candle
from exits import bracket, days
from mag7 import P, Q, mom, run, stats
from mix_macd import macd_trades
from swing_portfolio import sim
from swing_scanner import pit_top, pit_universe, scan

sw = Q > Q.rolling(150).mean()


def book(N):
    """momentum book daily returns on the point-in-time top N (mom_pit.py)"""
    X, live = pit_universe(pit_top(N))
    return run(mom(X, sw=sw.reindex(X.index).fillna(False).astype(float), live=live), X.pct_change(fill_method=None), "2018")


top = pit_top(100)
START = int(os.environ.get("START", 2018))
C = pd.DataFrame(list(Candle.objects.filter(ticker__in=sorted(set().union(*top.values())), interval="1d").values_list("ticker", "date", "open", "high", "low", "close", "volume")),
                 columns=["t", "d", "Open", "High", "Low", "Close", "Volume"])
BARS = {t: b.set_index(pd.to_datetime(b.d)).sort_index()[["Open", "High", "Low", "Close", "Volume"]].astype(float) for t, b in C.groupby("t")}
inpit = lambda t, d: t in top.get(d.year, ())
play = []
BARSP = {}                                                 # BARS with delisted names padded flat (for trade paths)
for t, b in BARS.items():
    c0 = b.Close
    if b.index[-1] < Q.index[-1] - pd.Timedelta(days=10):   # delisted: hold through the window at its last traded price (swing_pit.py)
        b = pd.concat([b, pd.DataFrame({k: b.Close.iloc[-1] for k in ("Open", "High", "Low", "Close")}, index=Q.index[Q.index > b.index[-1]][:63])])
    BARSP[t] = b
    o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
    for d, _, k, *_ in scan(t, c0, len(c0)):
        i = b.index.get_loc(pd.Timestamp(d))
        if d.year >= START and i >= 252 and i + 1 < len(c0) and i + 22 <= len(b) and "WATCH" not in k and inpit(t, b.index[i]):
            n = days(o, h, l, i, 21, .2, -9)
            play.append((b.index[i + 1], b.index[i + n], ("25" in k) * -2 + ("30 +" in k) * -1, t, bracket(o, h, l, c, i, 21, .2, -9),
                         pd.Series(c[i + 1:i + n + 1] / o[i + 1], b.index[i + 1:i + n + 1])))
play.sort(key=lambda q: q[0])
if __name__ == "__main__":
    macd = macd_trades(w=6, k=6, drop=-.2, bars={t: BARSP[t] for t, b in BARS.items() if len(b) > 252}, live=inpit, start=2018,
                       real={t: len(b) for t, b in BARS.items()})   # padded bars: a signal in the last 21 sessions before a delisting is kept
    S = {"playbook": play, "MACD 6/6 -20%": macd, "both": sorted(play + macd, key=lambda q: q[0])}
    per = lambda r: f"{stats(r)} | {stats(r[:'2019'])} | {stats(r['2020':'2023'])} | {stats(r['2024':])}"
    print(f"{'':44} 2018+ | 2018-19 | 2020-23 | 2024+  (CAGR / DD / Sharpe)")
    for lab, T in S.items():
        x = 100 * np.array([q[4] for q in T])
        print(f"{lab} trades on PIT 100: {len(x)} ({len(x) / 8.9:.0f}/yr), q10/50/90 {np.percentile(x, 10):.0f}/{np.median(x):.0f}/{np.percentile(x, 90):.0f}%, >= +20% {np.mean(x >= 19.9):.0%}, <= -15% {np.mean(x <= -15):.0%}")
    spy = Q.pct_change().fillna(0)["2018":] * 0 + yf.download("SPY", start="2017-01-01", progress=False, auto_adjust=True).Close.squeeze().pct_change().reindex(Q.index).fillna(0)["2018":]
    print(f"{'SPY buy & hold':44} {per(spy)}")
    print(f"{'QQQ buy & hold':44} {per(Q.pct_change().fillna(0)['2018':])}")
    for blab, r in (("Mag 7 (hindsight)", run(mom(P, sw=sw), start="2018")), ("PIT top 10", book(10)), ("PIT top 20", book(20)), ("PIT top 50", book(50))):
        print(f"{'momentum ' + blab + ' alone':44} {per(r)}")
        mb = (1 + r).cumprod()
        for lab, T in S.items():
            for N in (5, 10):
                e = sim(T, N, .002, mb.index.to_series(), mb, True)[3].pct_change().fillna(0)
                print(f"{'  + ' + lab + f' N={N}':44} {per(e)}")
