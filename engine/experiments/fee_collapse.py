"""Borrow fee collapse: the IBKR fee (IBorrowDesk daily max) falls below 5% after being >= 50% (or >= 100%) on some day of the
previous 20 calendar days (first such day per 60-day window). New lendable supply (lockup expiry, de-SPAC, shorts covered)
or a squeeze ending: does the stock drift after it?
Entry at the next session open, previous close >= $5 and 20-day dollar volume >= $1M; long return to the close h sessions later
(5/10/20/40), 20 bp a side; x = minus IWM. Short side = minus long minus the (now low) fee, reported as -x. Split-adjusted like
fee_shock_short. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- timeout 2h python -W ignore -m engine.experiments.fee_collapse"""
import numpy as np, pandas as pd
from pathlib import Path
import engine.data as D

COST, HS = .002, (5, 10, 20, 40)
B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee'])
B['ticker'] = B.ticker.astype(str)
B = B.groupby(['ticker', 'date']).fee.max().reset_index()
B = {t: x.set_index('date').fee.sort_index() for t, x in B[B.ticker.isin(set(B.ticker[B.fee >= 50]))].groupby('ticker')}
G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet'))
T = set(B) | {'IWM'}
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume'])
               .query('ticker in @T').assign(date=pd.Timestamp(d)) for d in G])
px = {t: x.set_index('date').sort_index() for t, x in g.groupby('ticker')}
IW = px['IWM']

def splits(t):
    old = sorted(Path('engine/.cache/splits').glob(f'{t}_*.parquet'))
    return pd.read_parquet(old[-1]) if old else D.splits(t)

rows = []
for t, f in B.items():
    p = px.get(t)
    if p is None or len(p) < 60: continue
    dv = (p.close * p.volume).rolling(20).mean()
    pk = f.rolling('20D').max().shift(1)
    for P in (50, 100):
        last = pd.Timestamp('1900-01-01')
        for d in f.index[(f < 5) & (pk >= P)]:
            if (d - last).days < 60: continue
            i = p.index.searchsorted(d, side='right')
            if i < 20 or i + 40 > len(p): continue
            c0 = p.close.iloc[i - 1]
            if not (c0 >= 5 and dv.iloc[i - 1] >= 1e6): continue
            w = p.iloc[i:i + 40][['open', 'close']].copy()
            if (w.index[-1] - w.index[0]).days > 70: continue
            bad = lambda: (w.close / w.close.shift(1)).pipe(lambda x: (x < .4) | (x > 2.5)).any()
            if bad() or not .4 < w.open.iloc[0] / c0 < 2.5:
                try: sp = splits(t)
                except Exception: continue
                for s in sp.itertuples():
                    ed = pd.Timestamp(s.execution_date)
                    if w.index[0] < ed <= w.index[-1]: w.loc[w.index < ed] *= s.split_from / s.split_to
                if bad(): continue
            last = d
            o = w.open.iloc[0]; iw = IW.close.reindex(w.index); iwo = IW.open.reindex(w.index).iloc[0]
            r = dict(t=t, d=d, P=P, px=c0, peak=pk.loc[d], fee=f.loc[d])
            for h in HS:
                r[f'long{h}'] = w.close.iloc[h - 1] / o - 1 - 2 * COST
                r[f'x{h}'] = w.close.iloc[h - 1] / o - iw.iloc[h - 1] / iwo
            rows.append(r)
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
R.to_csv('engine/reports/fee_collapse_rows.csv', index=False)

def st(r):
    r = r.dropna()
    if len(r) < 5: return f'n {len(r)}'
    top = max(1, len(r) // 20)
    return (f'n {len(r):4d} med {r.median() * 100:+6.1f} win {(r > 0).mean():4.0%} ex-top5% {r.sort_values().iloc[:-top].mean() * 100:+6.1f} '
            f'ex-bottom5% {r.sort_values().iloc[top:].mean() * 100:+6.1f} worst {r.min() * 100:+5.0f}')
out = [f'events {len(R)}; long % after 20 bp a side; x = long minus IWM (no cost)']
for P in (50, 100):
    for lo in (5, 10):
        S = R[(R.P == P) & (R.px >= lo)]
        out.append(f'\nfee was >= {P}% within 20 days, now < 5%, price >= ${lo}:')
        for c in ['long5', 'long10', 'long20', 'long40', 'x20']:
            out += [f'  {c:7s} all {st(S[c])}', f'  {"":7s} IS  {st(S[c][~S.oos])}', f'  {"":7s} OOS {st(S[c][S.oos])}']
        out.append('  by year (x20): ' + ', '.join(f'{y} {len(x)}:{x.median() * 100:+.1f}' for y, x in S.groupby(S.d.dt.year).x20))
print('\n'.join(out)); open('engine/reports/fee_collapse.txt', 'w').write('\n'.join(out) + '\n')
