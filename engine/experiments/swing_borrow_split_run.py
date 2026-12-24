"""Borrow split of 4%-day recoveries (things_to_try: stock-borrow data to split 4%-day recoveries: shares vs call spreads vs skip).
Trades: swing_entry.csv 4% day rules, entry pullback10 (the live sleeve, 2017+) and k0 (every signal, the session after the 4% day).
Borrow (engine.data.borrow(), IBKR via IBorrowDesk), no look-ahead: rows dated before the entry day.
  fee0 / av0 = last row in the 7 days before entry; fee5 / av5 = last row dated <= entry - 8 calendar days (~5 sessions earlier).
  fee up = fee0 >= 1.5 x fee5 and fee0 - fee5 >= 0.25 pt; avail drop = av0 <= 0.5 x av5.
Shares: the trade's own r (+20% / 21 sessions / no stop). Call spread (pullback10, 2020-03+, EOD chains via swing_options_l12):
long call nearest the entry close at the ask, short nearest close x 1.10 at the bid, first expiration 25-45 days, closed at the
bid/ask on the trade's exit day; P&L in % of debit. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- timeout 2h env THREADS=1 python -W ignore -m engine.experiments.swing_borrow_split_run"""
import numpy as np, pandas as pd
import engine.experiments.swing_wheel.swing_options_l12 as L

T = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
T = T[T.rule.str.contains('4%') & T.entry.isin(['pullback10', 'k0'])].drop_duplicates(['entry', 't', 'd_in']).reset_index(drop=True)
B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee', 'available'],
                    filters=[('ticker', 'in', sorted(set(T.t)))])
B = {t: g.groupby('date')[['fee', 'available']].max().sort_index() for t, g in B.groupby('ticker', observed=True)}

def last(b, lo, hi):
    x = b[(b.index >= lo) & (b.index < hi)] if b is not None else None
    return (x.fee.iloc[-1], x.available.iloc[-1]) if x is not None and len(x) else (np.nan, np.nan)
for i, x in T.iterrows():
    b = B.get(x.t)
    T.loc[i, ['fee0', 'av0']] = last(b, x.d_in - pd.Timedelta(days=7), x.d_in)
    T.loc[i, ['fee5', 'av5']] = last(b, x.d_in - pd.Timedelta(days=15), x.d_in - pd.Timedelta(days=7))
T['oos'] = T.d_in >= '2024-01-01'
T['fee_b'] = pd.cut(T.fee0, [-1, .3, 1, 5, 1e9], labels=['<=0.3% (GC)', '0.3-1%', '1-5%', '>5%'])
T['fee_up'] = (T.fee0 >= 1.5 * T.fee5) & (T.fee0 - T.fee5 >= .25)
T['av_drop'] = T.av0 <= .5 * T.av5
T['flag'] = T.fee_up | T.av_drop | (T.fee0 > .3)

# call spread on pullback10 trades with cached EOD chains
cs = {}
for x in L.trades():
    try: s = L.spread(x['t'], x['d_in'], x['d_out'], 'C', x['S'][0], x['S'][0] * 1.1, 25, 45, x['S'][-1])
    except Exception: s = None
    if s and s[0] > 0: cs[(x['t'], x['d_in'])] = s[1] / s[0] - 1
T['cs'] = [cs.get((t, d)) if e == 'pullback10' else np.nan for e, t, d in zip(T.entry, T.t, T.d_in)]
T['cs'] = T.cs.astype(float)
T.drop(columns=['path']).to_csv('engine/reports/swing_borrow_split_rows.csv', index=False)

def st(r):
    r = r.dropna()
    if len(r) < 3: return f'n {len(r)}'
    top = max(1, len(r) // 20)
    return (f'n {len(r):3d} med {r.median() * 100:+6.1f} win {(r > 0).mean():4.0%} ex-top5% mean {r.sort_values().iloc[:-top].mean() * 100:+6.1f} '
            f'p5 {r.quantile(.05) * 100:+6.1f} worst {r.min() * 100:+5.0f} >=15% {(r >= .15).mean():3.0%}')
out = [f'trades with a borrow row in the 7 days before entry: ' + ', '.join(
    f'{e} {g.fee0.notna().sum()}/{len(g)}' for e, g in T.groupby('entry'))]
for e, g in T.groupby('entry'):
    g = g[g.fee0.notna()]
    out.append(f'\n==== {e}: fee0 median {g.fee0.median():.2f}% p90 {g.fee0.quantile(.9):.2f}% max {g.fee0.max():.1f}%; '
               f'fee up {g.fee_up.sum()}, avail drop {g.av_drop.sum()}, any flag {g.flag.sum()}')
    for lbl, m in [('all', g.r.notna())] + [(f'fee {b}', g.fee_b == b) for b in g.fee_b.cat.categories] + \
                  [('fee up', g.fee_up), ('avail drop', g.av_drop), ('any flag', g.flag), ('no flag', ~g.flag)]:
        h = g[m]
        out += [f'  {lbl:16s} shares IS  {st(h.r[~h.oos])}', f'  {"":16s} shares OOS {st(h.r[h.oos])}']
        if e == 'pullback10' and h.cs.notna().sum() >= 3:
            out += [f'  {"":16s} callsp IS  {st(h.cs[~h.oos])}', f'  {"":16s} callsp OOS {st(h.cs[h.oos])}']
print('\n'.join(out)); open('engine/reports/swing_borrow_split.txt', 'w').write('\n'.join(out) + '\n')
