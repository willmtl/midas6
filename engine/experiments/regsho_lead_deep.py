"""Deeper look at the surviving Reg SHO short lead (regsho_short_borrow.md, regsho_iv_rank.md): breakout joiners >= $10,
shortable at IB, plain 20-session short, median +4.4% (n 53). Questions:
  1. Does it hold on a wider, pre-defined set: every Nasdaq threshold-list joiner (first day on after 10 sessions off),
     price >= $5 / $10 / $20, 20-day dollar volume >= $1M, with and without the 20-session-high breakout?
  2. Holding period 5 / 10 / 20 / 40 sessions; market-hedged (long IWM for the same window, same notional).
  3. Year by year, entry fee bucket, and the squeeze flag: skip when IB shares available fell >= 50% over the 5 sessions
     before entry.
Same mechanics as regsho_short_borrow: short at the next open after the join, cover at the close h sessions later,
split-adjusted, real IB borrow accrued /360, 20 bp a side. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- timeout 2h python -W ignore -m engine.experiments.regsho_lead_deep"""
import numpy as np, pandas as pd
from pathlib import Path
import engine.data as D

COST, HS = .002, (5, 10, 20, 40)
G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet') if '2019-09-01' <= p.stem)
TH = {p.stem: p for p in Path('engine/.cache/regsho').glob('*.parquet')}
on = pd.DataFrame({d: pd.Series(True, index=pd.read_parquet(TH[d]).t.unique()) for d in G if d in TH}).T
on = on.fillna(False).astype(bool); on.index = pd.to_datetime(on.index)
T = set(on.columns) | {'IWM'}
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'high', 'close', 'volume'])
               .query('ticker in @T').assign(date=pd.Timestamp(d)) for d in G])
O, H, C, V = (g.pivot_table(index='date', columns='ticker', values=k) for k in ('open', 'high', 'close', 'volume'))
on = on.reindex(index=C.index, columns=C.columns, fill_value=False)
bo = (C >= C.shift(1).rolling(20, 20).max()).rolling(6, 1).max().fillna(0).astype(bool)   # breakout within the last 6 sessions
join = on & ~on.shift(1).rolling(10, 1).max().fillna(0).astype(bool)
join &= (C >= 5) & ((C * V).rolling(20).mean() >= 1e6)
B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee', 'available'],
                    filters=[('ticker', 'in', list(T))])
B = {t: x.groupby('date')[['fee', 'available']].max().sort_index() for t, x in B.groupby('ticker', observed=True)}

def splits(t):
    old = sorted(Path('engine/.cache/splits').glob(f'{t}_*.parquet'))
    return pd.read_parquet(old[-1]) if old else D.splits(t)

rows = []
ii, jj = np.nonzero(join.values)
print('joiners >= $5', len(ii), flush=True)
for i, j in zip(ii, jj):
    t, d = C.columns[j], C.index[i]
    w = pd.DataFrame({'open': O.iloc[i + 1:i + 41, j], 'close': C.iloc[i + 1:i + 41, j]}).dropna()
    if len(w) < 40 or (w.index[-1] - w.index[0]).days > 70: continue
    try: sp = splits(t)
    except Exception: continue
    for s in sp.itertuples():
        ed = pd.Timestamp(s.execution_date)
        if w.index[0] < ed <= w.index[-1]: w.loc[w.index < ed] *= s.split_from / s.split_to
    if ((w.close / w.close.shift(1)).dropna().pipe(lambda x: (x < .4) | (x > 2.5))).any(): continue   # unhandled split
    o = w.open.iloc[0]
    b = B.get(t)
    pre = b[(b.index < w.index[0]) & (b.index >= w.index[0] - pd.Timedelta(days=7))] if b is not None else None
    fee0, av0 = (pre.fee.iloc[-1], pre.available.iloc[-1]) if pre is not None and len(pre) else (np.nan, np.nan)
    pre5 = b[(b.index < w.index[0] - pd.Timedelta(days=6)) & (b.index >= w.index[0] - pd.Timedelta(days=14))] if b is not None else None
    av5 = pre5.available.iloc[-1] if pre5 is not None and len(pre5) else np.nan
    fee = (b.fee.reindex(b.index.union(w.index)).ffill().reindex(w.index) if b is not None else pd.Series(np.nan, w.index)).fillna(fee0)
    days = np.diff(np.r_[w.index.values, (w.index[-1] + pd.Timedelta(days=1)).to_datetime64()]).astype('timedelta64[D]').astype(int)
    carry = (fee / 100 / 360 * days * w.close / o).cumsum()
    iw = C['IWM'].reindex(w.index); iwo = O['IWM'].reindex(w.index).iloc[0]
    r = dict(t=t, d=d, px=C.iat[i, j], bo=bo.iat[i, j], fee0=fee0, av0=av0, avchg=av0 / av5 - 1 if av5 > 0 else np.nan)
    for h in HS:
        r[f'p{h}'] = -(w.close.iloc[h - 1] / o - 1) - carry.iloc[h - 1] - 2 * COST
        r[f'hedged{h}'] = r[f'p{h}'] + (iw.iloc[h - 1] / iwo - 1) - 2 * COST
    rows.append(r)
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
R.to_csv('engine/reports/regsho_lead_deep_rows.csv', index=False)

def st(r):
    r = r.dropna()
    if len(r) < 5: return f'n {len(r)}'
    top = max(1, len(r) // 20)
    return (f'n {len(r):4d} med {r.median() * 100:+6.1f} win {(r > 0).mean():4.0%} ex-top5% {r.sort_values().iloc[:-top].mean() * 100:+6.1f} '
            f'p5 {r.quantile(.05) * 100:+6.1f} worst {r.min() * 100:+5.0f}')
def block(name, S, col='p20'):
    return [f'{name:44s} all {st(S[col])}', f'{"":44s} IS  {st(S[col][~S.oos])}', f'{"":44s} OOS {st(S[col][S.oos])}']

sh = R[R.av0 > 0]
lead = sh[(sh.px >= 10) & sh.bo]
out = [f'joiner events with 40 sessions of clean bars {len(R)}; shortable at IB on entry {len(sh)}; '
       f'% of entry notional, after borrow and 20 bp a side', '\n1. event set (20-session short, shortable):']
for lo in (5, 10, 20):
    for b, nm in ((True, 'with breakout'), (False, 'no breakout')):
        out += block(f'price >= ${lo}, {nm}', sh[(sh.px >= lo) & (sh.bo == b)])
out.append('\n2. holding period and IWM hedge, lead set (>= $10, breakout, shortable):')
for h in HS:
    out += block(f'{h} sessions plain', lead, f'p{h}') + block(f'{h} sessions hedged with IWM', lead, f'hedged{h}')
out.append('\n   same, all joiners >= $10 shortable (breakout or not):')
for h in HS:
    out += block(f'{h} sessions hedged with IWM', sh[sh.px >= 10], f'hedged{h}')
out.append('\n3. lead set by year (20 sessions plain):')
out += [f'  {y}  {st(x.p20)}' for y, x in lead.groupby(lead.d.dt.year)]
out.append('   by entry fee:')
out += [f'  {b:>7s} {st(x.p20)}' for b, x in lead.groupby(pd.cut(lead.fee0, [-1, 1, 10, 50, 1e9], labels=['<=1%', '1-10%', '10-50%', '>50%']), observed=True)]
out.append('   squeeze flag (IB shares available change over the 5 sessions before entry):')
out += block('available fell >= 50% (skip these)', lead[lead.avchg <= -.5]) + block('rest', lead[~(lead.avchg <= -.5)])
out += block('all joiners >= $10: available fell >= 50%', sh[(sh.px >= 10) & (sh.avchg <= -.5)]) + block('all joiners >= $10: rest', sh[(sh.px >= 10) & ~(sh.avchg <= -.5)])
print('\n'.join(out)); open('engine/reports/regsho_lead_deep.txt', 'w').write('\n'.join(out) + '\n')
