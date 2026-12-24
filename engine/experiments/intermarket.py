"""Intermarket timing rules for QQQ / SPY, 2017+ daily bars, signal at today's close, position from tomorrow, 2 bp per switch:
- Dow theory (Hamilton / Rhea; Brown, Goetzmann & Kumar 1998, JF "The Dow theory: William Peter Hamilton's track
  record reconsidered"): bull market confirmed only when both the industrials (DIA) and transports (IYT) are in an
  uptrend. Uptrend = close > 200-day SMA; also the 52-week-high confirmation variant (both made a 52w high within 63 days
  and neither made a 52w low since).
- Dollar (Murphy, "Intermarket analysis"): long when the dollar (UUP) is below its 200-day SMA.
- Copper/gold ratio (Gundlach): long when CPER/GLD is above its 200-day SMA (growth on).
CAGR / Sharpe / max DD [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/intermarket.py"""
import numpy as np
import pandas as pd
from engine import data

d = pd.DataFrame({tk: data.bars(tk, '2016-01-01').adj_close for tk in ('SPY', 'QQQ', 'DIA', 'IYT', 'UUP', 'CPER', 'GLD')}).dropna()
r = d.pct_change()
up = d > d.rolling(200).mean()
hi, lo = d >= d.rolling(252).max(), d <= d.rolling(252).min()
since = lambda m: m.astype(int).groupby(m.astype(int).cumsum()).cumcount()   # days since the flag was last true
recent_hi = (since(hi.DIA) < 63) & (since(hi.IYT) < 63) & (since(hi.DIA) < since(lo.DIA)) & (since(hi.IYT) < since(lo.IYT))
cg = d.CPER / d.GLD
RULES = {'Dow: DIA & IYT > SMA200': up.DIA & up.IYT, 'Dow: 52w-high confirmation': recent_hi,
         'UUP < SMA200': ~up.UUP, 'copper/gold > SMA200': cg > cg.rolling(200).mean(), 'own > SMA200 (control)': None}


def show(s):
    def one(z):
        eq = (1 + z).cumprod()
        return f"CAGR {(eq.iloc[-1] ** (252 / len(z)) - 1) * 100:+5.1f}% Shp {z.mean() / z.std() * 252 ** .5:.2f} DD {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+.0f}%"
    return ' | '.join(one(z) for z in (s, s[:'2021'], s['2022':]))


for tk in ('QQQ', 'SPY'):
    print(f"\n{tk}  [all | <=2021 | 2022+]")
    print(f"  {'buy-and-hold':28s} {show(r[tk]['2017':])}")
    for lab, m in RULES.items():
        m = (up[tk] if m is None else m).astype(float)
        z = (m.shift() * r[tk] - m.diff().abs() * 2e-4)['2017':]
        print(f"  {lab:28s} {show(z)}  in {m['2017':].mean():.0%}")
