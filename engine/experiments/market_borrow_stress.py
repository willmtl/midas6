"""Market-wide borrow stress from IBorrowDesk as a QQQ / IWM timing signal (the live stack is a QQQ wheel).
Daily universe: US names with close >= $5 and 20-day dollar volume >= $5M (grouped bars, previous session). Series:
  htb   = share of the universe with IBKR fee >= 5%            (hard to borrow)
  fee   = median log(1 + fee) of the universe
  avail = median 5-session change of log(1 + shares available) (falling = shorts piling in)
Each as a z-score against its own past 252 sessions (no look-ahead; IBorrowDesk date d is known by the close of d).
Target: QQQ and IWM from the next open to the close h sessions later (h = 1, 5, 20); quintiles of the z-score, IS <= 2023,
OOS 2024+. Medians, not means.
  deck-stack exec backend -- timeout 1h python -W ignore -m engine.experiments.market_borrow_stress"""
import numpy as np, pandas as pd
from pathlib import Path

B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee', 'available'])
B['ticker'] = B.ticker.astype(str)
B = B.groupby(['ticker', 'date'])[['fee', 'available']].max().reset_index()
G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet'))
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume']).assign(date=pd.Timestamp(d)) for d in G])
C = g.pivot_table(index='date', columns='ticker', values='close')
O = g.pivot_table(index='date', columns='ticker', values='open')
DV = (C * g.pivot_table(index='date', columns='ticker', values='volume')).rolling(20, 10).mean()
U = ((C >= 5) & (DV >= 5e6)).shift(1)   # previous session's universe
F = B.pivot_table(index='date', columns='ticker', values='fee').reindex(index=C.index, columns=C.columns).ffill(limit=3)
A = np.log1p(B.pivot_table(index='date', columns='ticker', values='available')).reindex(index=C.index, columns=C.columns).ffill(limit=3)
F, A = F.where(U == True), A.where(U == True)
S = pd.DataFrame({'htb': (F >= 5).sum(1) / F.notna().sum(1), 'fee': np.log1p(F).median(1), 'avail': A.diff(5).median(1),
                  'n': F.notna().sum(1)})
S = S[S.n >= 300]
Z = (S - S.rolling(252, 120).mean().shift(1)) / S.rolling(252, 120).std().shift(1)
rows = []
for etf in ('QQQ', 'IWM'):
    for h in (1, 5, 20):
        fwd = C[etf].shift(-h) / O[etf].shift(-1) - 1   # next open -> close h sessions later
        for k in ('htb', 'fee', 'avail'):
            z = Z[k].dropna(); y = fwd.reindex(z.index)
            q = pd.qcut(z, 5, labels=False)
            for oos in (False, True):
                m = (z.index >= '2024-01-01') == oos
                rows.append(dict(etf=etf, h=h, sig=k, half='OOS' if oos else 'IS', **{f'q{i + 1}': y[m & (q == i)].median() * 100 for i in range(5)},
                                 n=int(m.sum()), corr=pd.Series(z[m]).corr(y[m], method='spearman')))
R = pd.DataFrame(rows)
out = [f'days {len(S)} ({S.index[0].date()} .. {S.index[-1].date()}), universe median {S.n.median():.0f} names; htb share median {S.htb.median():.1%}',
       'median % return next open -> close h sessions later, by quintile of the 252-day z-score (q1 low stress, q5 high); spearman corr',
       R.round(3).to_string(index=False)]
print('\n'.join(out)); open('engine/reports/market_borrow_stress.txt', 'w').write('\n'.join(out) + '\n')
S.join(Z, rsuffix='_z').to_csv('engine/reports/market_borrow_stress_rows.csv')
