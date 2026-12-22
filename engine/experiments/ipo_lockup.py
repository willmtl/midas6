"""IPO lockup expiry: is there a drop around 180 calendar days after listing (typical lockup) to short? Polygon IPO
calendar, US common stock on NASDAQ/NYSE, offer price not $10 (SPACs) and >= $4. Event day = first session on or after
listing + 180d. Abnormal return vs IWM, close-to-close, windows around the event: [-10,-1], [-5,+5], [0,+5], [0,+20].
Placebo: same windows around listing + 150d and + 210d. Price at event >= $3. No borrow cost (IPO shares are often
hard to borrow: subtract it before trading). IS <= 2023 | OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ipo_lockup.py"""
import os
import numpy as np
import pandas as pd
from engine import data

ipo = pd.DataFrame(data._cached('ipos_all', lambda: pd.DataFrame(data._polygon('/vX/reference/ipos', ipo_status='history', limit=1000))))
ipo = ipo[(ipo.security_type == 'CS') & ipo.primary_exchange.isin(['XNAS', 'XNYS']) & (ipo.currency_code == 'USD')]
px = ipo.final_issue_price.fillna(ipo.highest_offer_price)
ipo = ipo[(px >= 4) & (px != 10)].assign(ld=lambda x: pd.to_datetime(x.listing_date)).dropna(subset=['ld'])
ipo = ipo[(ipo.ld >= '2019-06-01') & (ipo.ld <= '2026-05-31')].drop_duplicates('ticker')
print(f"{len(ipo)} IPOs 2019-06..2026-05", flush=True)
iwm = data.bars('IWM', '2019-01-01')['adj_close']
W = {'[-10,-1]': (-10, -1), '[-5,+5]': (-5, 5), '[0,+5]': (0, 5), '[0,+20]': (0, 20)}
rows = []
for tk, ld in zip(ipo.ticker, ipo.ld):
    try:
        b = data.bars(tk, f'{ld:%Y-%m-%d}')
    except Exception:
        continue
    c, raw = b['adj_close'], b['close']   # split-adjusted returns (reverse splits are common); raw close for the $3 filter
    if len(c) < 32:   # the per-event window check below decides; no survive-240-sessions filter (look-ahead)
        continue
    gone = c.index[-1] < iwm.index[-1] - pd.Timedelta(days=7)   # delisted (or halted): a window past its last bar ends there
    for lag in (150, 180, 210):
        i = c.index.searchsorted(ld + pd.Timedelta(days=lag))
        if i < 11 or i >= len(c) or raw.iloc[i - 1] < 3:
            continue
        r = {'tk': tk, 'lag': lag, 'd': c.index[i]}
        for k, (a, b) in W.items():
            if i + b >= len(c) and not gone:   # window not complete yet in the data
                r[k] = np.nan; continue
            d0, d1 = c.index[i + a - 1], c.index[min(i + b, len(c) - 1)]   # close before the window's first day to its last day
            r[k] = c[d1] / c[d0] - 1 - (iwm.asof(d1) / iwm.asof(d0) - 1)
        rows.append(r)
df = pd.DataFrame(rows)
_tmp = str('engine/.cache/ipo_lockup.parquet') + ".tmp"
df.to_parquet(_tmp)
os.replace(_tmp, 'engine/.cache/ipo_lockup.parquet')
st = lambda r: (lambda r: f"{len(r):4d} {r.mean() * 100:+6.2f}% med {r.median() * 100:+6.2f}% t {r.mean() / r.std() * np.sqrt(len(r)):+5.1f}")(r.dropna())   # NaN: window not complete in the data
print("abnormal return vs IWM (short earns minus this): n mean median t | IS <=2023 | OOS 2024+")
for lag in (150, 180, 210):
    x = df[df.lag == lag]
    for k in W:
        r = x[k].clip(-1, 3)
        print(f"  day {lag} {k:8s} {st(r)} | {st(r[x.d.dt.year <= 2023])} | {st(r[x.d.dt.year >= 2024])}", flush=True)
