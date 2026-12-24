"""IPO lockup by size of the release: does the day-180 drop show up when the locked shares are large vs the float?
Release ratio = (shares outstanding after the IPO - shares offered) / shares offered, both from the Polygon IPO calendar
(shares_outstanding, max_shares_offered; no 424B4 parsing: the calendar has them for most listings). Same universe and
windows as ipo_lockup.py (US common stock, NASDAQ/NYSE, offer >= $4 and != $10, listed 2019-06..2026-05, event = first
session on or after listing + 180d, raw close >= $3 the day before). Abnormal return vs IWM, split-adjusted closes.
Placebo: + 150d and + 210d. Ratio terciles; IS <= 2023 | OOS 2024+; tails (top/bottom 5% trimmed, win rate).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ipo_lockup_shares.py"""
import numpy as np, pandas as pd
from engine import data
ipo = pd.read_parquet('engine/.cache/ipos_all.parquet')
ipo = ipo[(ipo.security_type == 'CS') & ipo.primary_exchange.isin(['XNAS', 'XNYS']) & (ipo.currency_code == 'USD')]
px = ipo.final_issue_price.fillna(ipo.highest_offer_price)
ipo = ipo[(px >= 4) & (px != 10)].assign(ld=lambda x: pd.to_datetime(x.listing_date)).dropna(subset=['ld'])
ipo = ipo[(ipo.ld >= '2019-06-01') & (ipo.ld <= '2026-05-31')].drop_duplicates('ticker')
n0 = len(ipo)
ipo = ipo[(ipo.shares_outstanding > ipo.max_shares_offered) & (ipo.max_shares_offered > 0)]
ipo['ratio'] = (ipo.shares_outstanding - ipo.max_shares_offered) / ipo.max_shares_offered
out = [f'IPOs {n0}, with shares outstanding > shares offered {len(ipo)} ({len(ipo) / n0:.0%} coverage); '
       f'release ratio median {ipo.ratio.median():.1f}x, p10 {ipo.ratio.quantile(.1):.1f}x, p90 {ipo.ratio.quantile(.9):.1f}x']
iwm = data.bars('IWM', '2019-01-01')['adj_close']
W = {'[-5,-1]': (-5, -1), '[0,+5]': (0, 5), '[0,+20]': (0, 20)}
rows = []
for tk, ld, ra in zip(ipo.ticker, ipo.ld, ipo.ratio):
    try: b = data.bars(tk, f'{ld:%Y-%m-%d}')
    except Exception: continue
    c, raw = b['adj_close'], b['close']
    if len(c) < 32: continue
    gone = c.index[-1] < iwm.index[-1] - pd.Timedelta(days=7)
    for lag in (150, 180, 210):
        i = c.index.searchsorted(ld + pd.Timedelta(days=lag))
        if i < 11 or i >= len(c) or raw.iloc[i - 1] < 3: continue
        r = {'tk': tk, 'lag': lag, 'd': c.index[i], 'ratio': ra}
        for k, (a, z) in W.items():
            if i + z >= len(c) and not gone: r[k] = np.nan; continue
            j0, j1 = c.index[i + a - 1], c.index[min(i + z, len(c) - 1)]
            r[k] = c[j1] / c[j0] - (iwm.asof(j1) / iwm.asof(j0))
        rows.append(r)
df = pd.DataFrame(rows)
df['q'] = pd.qcut(df.ratio, 3, labels=['small', 'mid', 'large'])
def st(r):
    r = r.dropna().clip(-1, 3)
    if len(r) < 5: return f'n {len(r)}'
    lo, hi = r.quantile(.05), r.quantile(.95); t = r[(r >= lo) & (r <= hi)]
    return (f'n {len(r):3d} mean {r.mean() * 100:+6.2f} med {r.median() * 100:+6.2f} trim5 {t.mean() * 100:+6.2f} '
            f'down {(r < 0).mean():.0%}')
out.append('abnormal return vs IWM, pt (short earns minus this). columns: all | IS <=2023 | OOS 2024+')
for lag in (180, 150, 210):
    for k in W:
        for q in ('small', 'mid', 'large'):
            x = df[(df.lag == lag) & (df.q == q)]
            out.append(f'day {lag} {k:8s} {q:5s} {st(x[k])} | {st(x[k][x.d.dt.year <= 2023])} | {st(x[k][x.d.dt.year >= 2024])}')
        x = df[df.lag == lag]
        out.append(f'day {lag} {k:8s} rank corr(ratio, abn) {x.ratio.rank().corr(x[k].rank()):+.3f}')
print('\n'.join(out))
open('engine/reports/ipo_lockup_shares.txt', 'w').write('\n'.join(out) + '\n')
