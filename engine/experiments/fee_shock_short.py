"""Does a high IBKR borrow fee by itself predict underperformance after the fee? (follow-up of regsho_lead_deep.md:
Reg SHO joiners >= $10 with fee >= 100% at entry, median +11% hedged, n 63, threshold picked post hoc.)
Events: every US name in the IBorrowDesk export whose daily max fee first reaches F (50 / 100 / 200%) after 30 calendar
days below F, shares available > 0 that day. Entry at the next session's open after the fee date (no look-ahead), previous
close >= $10 (also $5) and 20-day dollar volume >= $1M. Short h = 5/10/20/40 sessions, real fee accrued /360, 20 bp a side;
hedged = plus long IWM, same notional. A window with a one-day close ratio outside [0.4, 2.5] is split-adjusted from
engine.data.splits, or dropped if no split explains it. Flag: on the Nasdaq Reg SHO threshold list that day (2019-09+).
Bars from 2017. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- timeout 2h python -W ignore -m engine.experiments.fee_shock_short"""
import numpy as np, pandas as pd
from pathlib import Path
import engine.data as D

COST, HS, FS = .002, (5, 10, 20, 40), (50, 100, 200)
B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee', 'available'])
B['ticker'] = B.ticker.astype(str)
B = B.groupby(['ticker', 'date'])[['fee', 'available']].max().reset_index()
hot = set(B.ticker[B.fee >= min(FS)])
B = {t: x.set_index('date')[['fee', 'available']].sort_index() for t, x in B[B.ticker.isin(hot)].groupby('ticker')}
print('tickers ever at fee >=', min(FS), len(B), flush=True)

G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet'))
T = set(B) | {'IWM'}
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume'])
               .query('ticker in @T').assign(date=pd.Timestamp(d)) for d in G])
px = {t: x.set_index('date').sort_index() for t, x in g.groupby('ticker')}
IW = px['IWM']
TH = {pd.Timestamp(p.stem): set(pd.read_parquet(p).t) for p in Path('engine/.cache/regsho').glob('*.parquet')}

def splits(t):
    old = sorted(Path('engine/.cache/splits').glob(f'{t}_*.parquet'))
    return pd.read_parquet(old[-1]) if old else D.splits(t)

rows = []
for t, b in B.items():
    p = px.get(t)
    if p is None or len(p) < 60: continue
    dv = (p.close * p.volume).rolling(20).mean()
    for F in FS:
        hi = b.fee >= F
        # first day at >= F after 30 calendar days with every row below F
        last_hi = b.index.to_series().where(hi).ffill().shift(1)
        ev = b.index[hi & ((b.index.to_series() - last_hi).dt.days.fillna(1e9) > 30) & (b.available > 0)]
        for d in ev:
            i = p.index.searchsorted(d, side='right')   # next session strictly after the fee date
            if i < 20 or i + 40 > len(p): continue
            c0, dv0 = p.close.iloc[i - 1], dv.iloc[i - 1]
            if not (c0 >= 5 and dv0 >= 1e6): continue
            w = p.iloc[i:i + 40][['open', 'close']].copy()
            if (w.index[-1] - w.index[0]).days > 70: continue
            jump = (w.close / w.close.shift(1)).pipe(lambda x: (x < .4) | (x > 2.5)).any() or not .4 < w.open.iloc[0] / c0 < 2.5
            if jump:
                try: sp = splits(t)
                except Exception: continue
                for s in sp.itertuples():
                    ed = pd.Timestamp(s.execution_date)
                    if w.index[0] < ed <= w.index[-1]: w.loc[w.index < ed] *= s.split_from / s.split_to
                if (w.close / w.close.shift(1)).pipe(lambda x: (x < .4) | (x > 2.5)).any(): continue
            o = w.open.iloc[0]
            fee = b.fee.reindex(b.index.union(w.index)).ffill().reindex(w.index).fillna(b.fee.loc[d])
            days = np.diff(np.r_[w.index.values, (w.index[-1] + pd.Timedelta(days=1)).to_datetime64()]).astype('timedelta64[D]').astype(int)
            carry = (fee / 100 / 360 * days * w.close / o).cumsum()
            iw = IW.close.reindex(w.index); iwo = IW.open.reindex(w.index).iloc[0]
            r = dict(t=t, d=d, F=F, px=c0, fee0=b.fee.loc[d], regsho=t in TH.get(p.index[i - 1], set()) if p.index[i - 1] in TH else np.nan)
            for h in HS:
                r[f'p{h}'] = -(w.close.iloc[h - 1] / o - 1) - carry.iloc[h - 1] - 2 * COST
                r[f'hedged{h}'] = r[f'p{h}'] + (iw.iloc[h - 1] / iwo - 1) - 2 * COST
                r[f'long{h}'] = w.close.iloc[h - 1] / o - 1 - 2 * COST   # long side, no borrow (fee_shock_long.py)
                r[f'iwm{h}'] = iw.iloc[h - 1] / iwo - 1
            rows.append(r)
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
R.to_csv('engine/reports/fee_shock_short_rows.csv', index=False)

def st(r):
    r = r.dropna()
    if len(r) < 5: return f'n {len(r)}'
    top = max(1, len(r) // 20)
    return (f'n {len(r):4d} med {r.median() * 100:+6.1f} win {(r > 0).mean():4.0%} ex-top5% {r.sort_values().iloc[:-top].mean() * 100:+6.1f} '
            f'p5 {r.quantile(.05) * 100:+6.1f} worst {r.min() * 100:+5.0f}')
def block(name, S, col):
    return [f'{name:40s} all {st(S[col])}', f'{"":40s} IS  {st(S[col][~S.oos])}', f'{"":40s} OOS {st(S[col][S.oos])}']
out = [f'events {len(R)} (fee first reaching F after 30 days below, shortable, price >= $5, $1M/day); % of entry notional after borrow and 20 bp a side']
for F in FS:
    for lo in (10, 5):
        S = R[(R.F == F) & (R.px >= lo)]
        out.append(f'\nfee >= {F}%, price >= ${lo}:')
        for h in HS:
            out += block(f'  {h} sessions hedged with IWM', S, f'hedged{h}')
        out += block('  20 sessions plain', S, 'p20')
        if lo == 10:
            out += block('  20 hedged, on Reg SHO list', S[S.regsho == True], 'hedged20')
            out += block('  20 hedged, not on the list (2019-09+)', S[S.regsho == False], 'hedged20')
            out.append('  by year (20 hedged): ' + ', '.join(f'{y} {len(x)}:{x.median() * 100:+.1f}' for y, x in S.groupby(S.d.dt.year).hedged20))
print('\n'.join(out)); open('engine/reports/fee_shock_short.txt', 'w').write('\n'.join(out) + '\n')
