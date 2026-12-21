"""Follow-up to lead_lag.py: TLT's weekly return predicted next-week SPY / QQQ with the same sign in both halves.
Robustness with total returns (cash dividends added back on the ex-date: TLT pays monthly, and its ex-dividend drops
fall near the turn of the month): week anchors Monday..Friday, lookbacks 1 / 2 / 4 weeks, and the daily lag.
Slope t [all | <=2021 | 2022+], plus the next-week mean after TLT up vs down weeks (%).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/tlt_lead.py"""
import numpy as np
import pandas as pd
from engine import data


def tr(tk):   # total-return index from raw closes and cash dividends (no splits in TLT / SPY / QQQ since 2016)
    c = data.bars(tk, '2016-01-01').close
    d = data.dividends(tk)
    div = d.groupby(pd.to_datetime(d.ex_dividend_date)).cash_amount.sum().reindex(c.index).fillna(0)
    return ((c + div) / c.shift()).fillna(1).cumprod()


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


px = pd.DataFrame({tk: tr(tk) for tk in ('TLT', 'SPY', 'QQQ')}).dropna()
print(f"data {px.index[0]:%Y-%m-%d}..{px.index[-1]:%Y-%m-%d}")
for tgt in ('SPY', 'QQQ'):
    print(f"{tgt}: next-week return on TLT past-L-week return, slope t [all | <=2021 | 2022+]; next-week mean % after TLT up / down")
    for anchor in ('W-MON', 'W-TUE', 'W-WED', 'W-THU', 'W-FRI'):
        w = px.resample(anchor).last()
        w = w[w.index <= px.index[-1]]   # drop a partial last week
        for L in (1, 2, 4):
            z = pd.DataFrame({'x': w.TLT.pct_change(L), 'y': w[tgt].pct_change().shift(-1)}).dropna()
            ts = ' | '.join(f"{tstat(s.x, s.y):+.1f}" for s in (z, z[:'2021'], z['2022':]))
            print(f"  {anchor} L{L}  t {ts}   up {z.y[z.x > 0].mean() * 100:+.2f} down {z.y[z.x <= 0].mean() * 100:+.2f} (n {len(z)})")
    d = px.pct_change()
    z = pd.DataFrame({'x': d.TLT, 'y': d[tgt].shift(-1)}).dropna()
    print(f"  daily lag 1  t {' | '.join(f'{tstat(s.x, s.y):+.1f}' for s in (z, z[:'2021'], z['2022':]))}")
