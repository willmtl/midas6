"""Variance risk premium as a market predictor (Bollerslev, Tauchen & Zhou 2009, RFS "Expected stock returns and
variance risk premia"): VRP = implied variance (VIX^2 / 12, monthly) minus realized variance (sum of squared 5-minute
returns over the past 22 sessions); high VRP predicts higher returns over the next 1-3 months. SPY with VIX, QQQ with
VXN (FRED VIXCLS / VXNCLS), 5-minute bars 2017-2026 (close_pressure.py loader; overnight return added as one more
squared term). Monthly (end of month): slope t (3m overlapping: t / sqrt(3)) of the next 1 and 3-month return on VRP
[all | <=2021 | 2022+], and a book: long the index next month when VRP > its trailing 24-month median, else cash.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/btz_vrp.py"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data


def rv(tk, d):
    try:
        b = data.bars_5m(tk, d.strftime('%Y-%m-%d'))
    except Exception:
        return None
    return d, (np.log(b.close).diff().dropna() ** 2).sum()


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


for tk, vix in (('SPY', 'VIXCLS'), ('QQQ', 'VXNCLS')):
    b = data.bars(tk, '2016-12-01')
    with ThreadPoolExecutor(8) as ex:
        intr = pd.Series(dict(x for x in ex.map(lambda d: rv(tk, d), b.index) if x)).sort_index()
    ovn = np.log(b.open / b.close.shift()) ** 2
    rvd = (intr + ovn.reindex(intr.index).fillna(0))
    iv = data.fred(vix)
    iv = pd.Series(iv.values.ravel() if hasattr(iv, 'values') else iv, iv.index).astype(float).reindex(b.index).ffill().shift()   # FRED lag 1 session
    vrp = (iv / 100) ** 2 / 12 - rvd.rolling(22).sum().reindex(b.index)
    m = pd.DataFrame({'vrp': vrp, 'c': b.adj_close}).resample('ME').last().dropna()
    if b.index[-1] < b.index[-1] + pd.offsets.BMonthEnd(0):   # partial last month (data ends mid-month): not a month-end close
        m = m[m.index.to_period('M') < b.index[-1].to_period('M')]
    nxt = m.c.pct_change().shift(-1)
    print(f"\n{tk} / {vix}: {m.index[0]:%Y-%m}..{m.index[-1]:%Y-%m}, VRP mean {m.vrp.mean() * 1e4:.1f} (monthly var, bp^2/1e4)")
    for h in (1, 3):
        d = pd.DataFrame({'x': m.vrp, 'y': m.c.shift(-h) / m.c - 1}).dropna()
        print(f"  slope t next {h}m: " + ' | '.join(f"{tstat(s.x, s.y) / h ** .5:+.1f}" for s in (d, d[:'2021'], d['2022':])) + f"  (n {len(d)})")   # 3m: overlapping h-month windows: t / sqrt(h) (rough)
    hi = m.vrp > m.vrp.rolling(24, min_periods=12).median().shift()
    for lab, s in (('buy-and-hold', nxt), ('long when VRP high', nxt.where(hi, 0)), ('long when VRP low', nxt.where(~hi, 0))):
        s = s['2018':].dropna()
        print(f"  {lab:20s} " + ' | '.join(f"CAGR {((1 + z).prod() ** (12 / len(z)) - 1) * 100:+5.1f}% Shp {z.mean() / z.std() * 12 ** .5:+.2f}"
                                        for z in (s, s[:'2021'], s['2022':])))
