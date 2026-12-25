"""Subset vs whole universe for the borrow-stress series (user asked: is a subset better?). Same universe filter as
market_borrow_stress.py, then the hard-to-borrow share inside subsets: dollar-volume rank (top 500 / 501-1500 / rest),
price ($5-20 / $20+), and fee thresholds (>= 1% / 5% / 20%) on the whole universe. Each series -> 252-day z-score ->
dip + stress rule of market_borrow_stress3 (stress > IS 80th pct, ETF past 20 sessions < IS 33rd pct, hold 20, no overlap)
on IWM / QQQ / SPY, plus a 300-draw circular-shift placebo. Pick on IS; OOS is the check (subset picking = overfit risk).
  deck-stack exec backend -- timeout 1h python -W ignore -m engine.experiments.market_borrow_stress6"""
import numpy as np, pandas as pd
from pathlib import Path

B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee'])
B['ticker'] = B.ticker.astype(str)
B = B.groupby(['ticker', 'date']).fee.max().reset_index()
G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet'))
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume']).assign(date=pd.Timestamp(d)) for d in G])
C = g.pivot_table(index='date', columns='ticker', values='close')
O = g.pivot_table(index='date', columns='ticker', values='open')
DV = (C * g.pivot_table(index='date', columns='ticker', values='volume')).rolling(20, 10).mean()
U = ((C >= 5) & (DV >= 5e6)).shift(1) == True
F = B.pivot_table(index='date', columns='ticker', values='fee').reindex(index=C.index, columns=C.columns).ffill(limit=3).where(U)
rk = DV.shift(1).where(F.notna()).rank(axis=1, ascending=False); px = C.shift(1)
sub = {'all, fee>=5% (current)': (F.notna(), 5), 'top 500 by $vol': (rk <= 500, 5), '$vol rank 501-1500': ((rk > 500) & (rk <= 1500), 5),
       '$vol rank 1501+': (rk > 1500, 5), 'price $5-20': (px < 20, 5), 'price $20+': (px >= 20, 5),
       'all, fee>=1%': (F.notna(), 1), 'all, fee>=20%': (F.notna(), 20)}
S = {}
for k, (m, thr) in sub.items():
    f = F.where(m); S[k] = (f >= thr).sum(1) / f.notna().sum(1).replace(0, np.nan)
S = pd.DataFrame(S)[F.notna().sum(1) >= 300]
Z = ((S - S.rolling(252, 120).mean().shift(1)) / S.rolling(252, 120).std().shift(1)).dropna()
idx = Z.index; IS = idx < '2024-01-01'; n = len(idx)

def trades(sig, Ox, Cx, h=20):
    out, i = [], 0
    while i < n - h - 1:
        if sig[i]: out.append((i, Cx[i + h] / Ox[i + 1] - 1 - .0004)); i += h + 1
        else: i += 1
    return pd.Series([r for _, r in out], index=idx[[j for j, _ in out]], dtype=float)
rng = np.random.default_rng(0)
out = ['corr of each subset z-score with the current one: ' + ', '.join(f'{k} {Z[k].corr(Z.iloc[:, 0]):.2f}' for k in Z),
       'dip + stress, hold 20: n, median %, IS median, OOS n / median, placebo share >= real (300 shifts)']
for etf in ('IWM', 'QQQ', 'SPY'):
    Ox, Cx = O[etf].reindex(idx).values, C[etf].reindex(idx).values
    past = pd.Series(Cx / np.roll(Cx, 20) - 1, index=idx); past.iloc[:20] = np.nan
    dip = (past < past[IS].quantile(1 / 3)).values
    out.append(f'\n{etf}: dip alone median {trades(dip, Ox, Cx).median() * 100:+.2f}')
    for k in Z:
        hot = (Z[k] > Z[k][IS].quantile(.8)).values
        r = trades(dip & hot, Ox, Cx); o = r.index >= '2024'
        pl = [trades(dip & np.roll(hot, rng.integers(120, n - 120)), Ox, Cx).median() for _ in range(300)]
        out.append(f'  {k:24s} n {len(r):2d} med {r.median() * 100:+5.2f} | IS {r[~o].median() * 100:+5.2f} | OOS n {o.sum()} {r[o].median() * 100:+5.2f} '
                   f'| placebo >= real {(np.array(pl) >= r.median()).mean():5.1%}')
print('\n'.join(out)); open('engine/reports/market_borrow_stress6.txt', 'w').write('\n'.join(out) + '\n')
