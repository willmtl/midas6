"""Flat ETF borrow assumptions in our reports vs the real IBKR fee history (engine.data.borrow / IBorrowDesk), 2016-2026.
Per ticker: assumed %/yr (report), actual fee median / p90 / max, share of days above the assumption, days with 0 shares
available, and the longest run of such days. Rows: one per date (max over conids).
  deck-stack exec backend -- timeout 1h env THREADS=1 python -W ignore -m engine.experiments.etf_borrow_check"""
import pandas as pd

A = {  # ticker: (assumed %/yr, report)
    'TQQQ': (1, 'lev_etf_decay'), 'SQQQ': (4, 'lev_etf_decay'), 'SPY': (.5, 'rsi2_hedged_overlay, rsi2_short'),
    'QQQ': (.5, 'rsi2_short, techniques (short QQQ book)'), 'IWM': (.5, 'techniques hedge, rsi2_short'),
    'VXX': (None, 'vxx_* / techniques short-vol book'), 'UVXY': (None, 'techniques short-vol book'), 'SVXY': (None, 'vol'),
    **{t: (.5, 'rsi2_short') for t in ['XLU', 'XLP', 'XLV', 'DIA', 'XLK', 'XLF', 'XLI', 'XLB', 'XLY', 'XLE', 'EFA', 'EEM']},
    **{t: (1, 'fx_carry') for t in ['FXE', 'FXY', 'FXB', 'FXF', 'FXC', 'FXA', 'UUP']}}
B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee', 'available'],
                    filters=[('ticker', 'in', list(A))])
B['ticker'] = B.ticker.astype(str); B = B[B.date >= '2016-01-01']
out = ['ticker  assumed  report | days  first  fee med  p90   p99   max  | >assumed  avail=0 days  longest run (dates)']
for t, (a, rep) in A.items():
    g = B[B.ticker == t].groupby('date')[['fee', 'available']].max().sort_index()
    if not len(g): out.append(f'{t:5s} no IB rows'); continue
    f, z = g.fee, (g.available == 0)
    run = z.ne(z.shift()).cumsum()[z]; best = run.value_counts().idxmax() if z.any() else None
    span = f'{run[run == best].index[0].date()}..{run[run == best].index[-1].date()} ({(run == best).sum()}d)' if best else '-'
    over = f'{(f > a).mean():5.0%}' if a is not None else '   - '
    out.append(f'{t:5s} {"-" if a is None else f"{a:.1f}%":>6s}  {rep[:28]:28s} | {len(g):5d} {g.index[0].date()} {f.median():5.2f}% '
               f'{f.quantile(.9):5.2f} {f.quantile(.99):5.2f} {f.max():6.2f} | {over}  {z.sum():5d}  {span}')
    yr = f.groupby(f.index.year).median()
    out.append(f'      yearly median: ' + ' '.join(f'{y % 100:02d}:{v:.2f}' for y, v in yr.items()))
print('\n'.join(out)); open('engine/reports/etf_borrow_check.txt', 'w').write('\n'.join(out) + '\n')

# lev_etf_decay re-run with the real daily TQQQ / SQQQ fee (carried forward; 1% / 4% before the first IB row)
s = open('engine/experiments/swing_wheel/lev_etf_decay.py').read()
old = '(nT * .01 + nS * .04) / 252'; assert old in s
F = B[B.ticker.isin(['TQQQ', 'SQQQ'])].pivot_table(index='date', columns='ticker', values='fee', aggfunc='max')
s = s.replace(old, '(nT * FT.get(d, 1.) + nS * FS.get(d, 4.)) / 25200')
s = s.replace('def pair(', "FT, FS = (F[c].reindex(ix.union(F.index)).ffill().reindex(ix) for c in ('TQQQ', 'SQQQ'))\ndef pair(", 1)
print('\n== lev_etf_decay with real IB fees'); exec(s)
