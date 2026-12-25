"""Follow-up of market_borrow_stress.txt: the share of liquid names that are hard to borrow (IBKR fee >= 5%), as a z-score
against its past 252 sessions, top quintile -> IWM / QQQ up more over the next 20 sessions in IS and OOS. Checks:
  1. non-overlapping episodes: first top-quintile day, then skip 20 sessions; median and count per year;
  2. is it just "buy after a fall"? double sort on the past 20-session return of the ETF (terciles) x htb z (top fifth or not);
  3. for the QQQ wheel (0.20-delta ~7-DTE puts): worst close over the next 5 sessions vs entry, by htb quintile.
Threshold = the IS (<= 2023) 80th percentile of the z-score, applied to both halves (no look-ahead in the cut).
  deck-stack exec backend -- python -W ignore -m engine.experiments.market_borrow_stress2"""
import numpy as np, pandas as pd
S = pd.read_csv('engine/reports/market_borrow_stress_rows.csv', index_col=0, parse_dates=True)
z = ((S.htb - S.htb.rolling(252, 120).mean().shift(1)) / S.htb.rolling(252, 120).std().shift(1)).dropna()
cut = z[z.index < '2024-01-01'].quantile(.8)
px = {}
for d in S.index:
    g = pd.read_parquet(f'engine/.cache/grouped/{d:%Y-%m-%d}.parquet', columns=['ticker', 'open', 'close']).set_index('ticker')
    px[d] = g.loc[['QQQ', 'IWM']].stack()
P = pd.DataFrame(px).T
out = [f'htb z cut (IS 80th pct) {cut:.2f}; days above: IS {(z[z.index < "2024"] > cut).sum()}, OOS {(z[z.index >= "2024"] > cut).sum()}']
for etf in ('IWM', 'QQQ'):
    O, C = P[(etf, 'open')], P[(etf, 'close')]
    f20 = (C.shift(-20) / O.shift(-1) - 1).reindex(z.index)
    past = (C / C.shift(20) - 1).reindex(z.index)
    hi = z > cut
    # 1. episodes
    ep, skip = [], None
    for d in z.index[hi]:
        if skip is not None and d <= skip: continue
        ep.append(d); i = z.index.get_loc(d); skip = z.index[min(i + 20, len(z) - 1)]
    e = f20.reindex(ep).dropna()
    base = f20.dropna()
    out.append(f'\n{etf}: 20-session return, next open -> close')
    out.append(f'  all days median {base.median() * 100:+.2f} (IS {base[base.index < "2024"].median() * 100:+.2f}, OOS {base[base.index >= "2024"].median() * 100:+.2f})')
    out.append(f'  episodes n {len(e)} median {e.median() * 100:+.2f} win {(e > 0).mean():.0%} (IS n {(e.index < "2024").sum()} {e[e.index < "2024"].median() * 100:+.2f}, '
               f'OOS n {(e.index >= "2024").sum()} {e[e.index >= "2024"].median() * 100:+.2f}); ex-best {e.sort_values().iloc[:-1].median() * 100:+.2f}')
    out.append('  episodes: ' + ', '.join(f'{d:%Y-%m-%d} {r * 100:+.1f}' for d, r in e.items()))
    # 2. double sort
    t = pd.qcut(past, 3, labels=['fell', 'flat', 'rose'])
    for lab in ['fell', 'flat', 'rose']:
        m = t == lab
        a, b = f20[m & hi].dropna(), f20[m & ~hi].dropna()
        out.append(f'  past 20d {lab:4s}: htb high n {len(a):4d} med {a.median() * 100:+.2f} | rest n {len(b):4d} med {b.median() * 100:+.2f}'
                   f' | OOS high {a[a.index >= "2024"].median() * 100:+.2f} rest {b[b.index >= "2024"].median() * 100:+.2f}')
    # 3. wheel risk
    if etf == 'QQQ':
        lo5 = pd.concat([C.shift(-k) for k in range(1, 6)], axis=1).min(1).reindex(z.index) / C.reindex(z.index) - 1
        q = pd.qcut(z, 5, labels=False)
        out.append('  QQQ worst close next 5 sessions vs today, by htb quintile: median / 10th pct / share below -3%: ' +
                   '; '.join(f'q{i + 1} {lo5[q == i].median() * 100:+.2f} / {lo5[q == i].quantile(.1) * 100:+.2f} / {(lo5[q == i] < -.03).mean():.0%}' for i in range(5)))
print('\n'.join(out)); open('engine/reports/market_borrow_stress2.txt', 'w').write('\n'.join(out) + '\n')
