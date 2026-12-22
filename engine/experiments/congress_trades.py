"""Senator stock trades (Ziobrowski, Cheng, Boyd & Ziobrowski 2004, JFQA: senators beat the market by ~12%/yr; Eggers &
Hainmueller 2013 and Belmont et al. 2022: no edge after 2004 / STOCK Act). Data: senate-stock-watcher aggregate JSON
(raw GitHub data file, curl'd to engine/.cache/congress/senate.json): transaction date, ticker, type, amount band. The
filing date is not in the file and the STOCK Act allows 45 days, so the tradable entry is the first close on or after
transaction + 45 calendar days (conservative). Excess return vs SPY over 20/60/120 sessions after that, and the
informational version from the transaction date itself (not tradable). Purchases vs sales, all / >= $50k, [all | <=2021 | 2022+],
t on calendar-month-clustered means (one mean per month; 60/120d windows overlap months: t / sqrt(h / 21)).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/congress_trades.py"""
import json
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data

T = pd.DataFrame(json.load(open('engine/.cache/congress/senate.json')))
T = T[(T.asset_type == 'Stock') & T.ticker.str.fullmatch(r'[A-Z]{1,5}')].copy()
T['d'] = pd.to_datetime(T.transaction_date, format='%m/%d/%Y', errors='coerce')
T = T[T.d >= '2017-01-01'].dropna(subset=['d'])
T['buy'] = T.type.str.startswith('Purchase')
T['big'] = ~T.amount.str.startswith(('$1,001', '$15,001'))
print(f"{len(T)} stock trades {T.d.min():%Y-%m-%d}..{T.d.max():%Y-%m-%d}, buys {T.buy.sum()}, senators {T.senator.nunique()}")
spy = data.bars('SPY', '2016-12-01').adj_close


def px(tk):
    try:
        return tk, data.bars(tk, '2016-12-01').adj_close
    except Exception:
        return tk, None


with ThreadPoolExecutor(8) as ex:
    P = dict(ex.map(px, T.ticker.unique()))
rows = []
for t in T.itertuples():
    c = P.get(t.ticker)
    if c is None or len(c) < 50:
        continue
    for lab, d0 in (('trade day', t.d), ('+45d', t.d + pd.Timedelta(days=45))):
        i = c.index.searchsorted(d0)
        if c.index[0] > t.d or i >= len(c):
            continue
        j = spy.index.searchsorted(c.index[i])
        gone = c.index[-1] < spy.index[-1] - pd.Timedelta(days=10)   # delisted: exit at its last close, not dropped
        for h in (20, 60, 120):
            if (i + h < len(c) or gone) and j + h < len(spy):
                k = min(i + h, len(c) - 1)
                rows.append(dict(d=c.index[i], when=lab, h=h, buy=t.buy, big=t.big,
                                 x=c.iloc[k] / c.iloc[i] - spy.asof(c.index[k]) / spy.iloc[j]))
R = pd.DataFrame(rows).set_index('d').sort_index()


def one(s, h=20):
    s = s.groupby(s.index.to_period('M')).mean()   # month-clustered
    # h-session windows overlap across ~h / 21 adjacent months: t / sqrt(h / 21) (rough)
    return f"{s.mean() * 100:+5.2f}% t {s.mean() / s.std() * len(s) ** .5 / max(1, h / 21) ** .5:+4.1f}" if len(s) > 5 else '   n/a'


print("excess return vs SPY, month-clustered  [all | <=2021 | 2022+]")
for when in ('trade day', '+45d'):
    for buy in (True, False):
        for big in (False, True):
            for h in (20, 60, 120):
                s = R.x[(R.when == when) & (R.buy == buy) & (R.h == h) & (R.big | (not big))]
                print(f"  {when:9s} {'buys ' if buy else 'sales'} {'>=$50k' if big else 'all   '} {h:3d}d n {len(s):5d}  "
                      + ' | '.join(one(z, h) for z in (s, s[:'2021'], s['2022':])))
