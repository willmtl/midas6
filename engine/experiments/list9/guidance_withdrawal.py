# Guidance withdrawals (List 9 #5): 8-Ks saying the company withdraws/suspends its guidance. One event per ticker per 180d.
# Reaction = filing-date session close vs prior close; entry = open of the next session; forward 5/21/63 sessions vs SPY.
# COVID wave (2020-03..2020-06) is split out (top-event cluster); rest split IS <2024 / OOS 2024+.
# Control: the same tickers' other 1-day moves <= -5% away (+-250 sessions) from any withdrawal filing.
# Output: engine/reports/guidance_withdrawal.txt, guidance_withdrawal_rows.csv
import numpy as np, pandas as pd
from engine.experiments.list9.ev import filings, dedupe, bars, fwd, tails
F = dedupe(filings('"withdrawing its guidance"', '"withdrew its guidance"', '"withdraw its guidance"',
                   '"withdrawing its full-year guidance"', '"withdrawing its financial guidance"', '"suspending its guidance"',
                   '"withdrawing its previously issued guidance"', '"withdraw its previously issued"'), 180)
print('withdrawal filings (deduped)', len(F), flush=True)
rows, ctl = [], []
for tk, g in F.groupby('ticker'):
    b = bars(tk)
    if b is None: continue
    r = b.close.pct_change(); bad = set()
    for d in g.filed:
        i = b.index.searchsorted(d)
        if i < 1 or i + 64 >= len(b): continue
        bad |= set(range(i - 250, i + 250))
        rows.append(dict(t=tk, d=b.index[i], day=r.iloc[i], px=b.close.iloc[i], **{f'f{h}': fwd(b, i + 1, h) for h in (5, 21, 63)}))
    for i in np.where(r.values <= -0.05)[0]:
        if i in bad or i < 1 or i + 64 >= len(b): continue
        ctl.append(dict(t=tk, d=b.index[i], day=r.iloc[i], **{f'f{h}': fwd(b, i + 1, h) for h in (5, 21, 63)}))
R, C = pd.DataFrame(rows), pd.DataFrame(ctl)
R = R[R.px >= 3]; C = C[C.t.isin(R.t)]
R.to_csv('engine/reports/guidance_withdrawal_rows.csv', index=False)
covid = (R.d >= '2020-03-01') & (R.d < '2020-07-01')
out = [f'withdrawals with bars, px>=3: {len(R)} ({R.t.nunique()} tickers); COVID wave {covid.sum()}; '
       f'IS ex-COVID {((R.d < "2024") & ~covid).sum()}; OOS {(R.d >= "2024").sum()}; controls {len(C)}',
       '  ' + tails(R.day, 'filing-day reaction all') , '  ' + tails(R[~covid].day, 'filing-day reaction ex-COVID')]
for name, X in (('all', R), ('COVID wave', R[covid]), ('ex-COVID', R[~covid]), ('ex-COVID, filing day <= -5%', R[~covid & (R.day <= -.05)]),
                ('ex-COVID, filing day > -5%', R[~covid & (R.day > -.05)])):
    out.append(f'\n== {name}')
    for h in (5, 21, 63):
        out.append('  ' + tails(X[f'f{h}'], f'{h:2d}d all'))
        out.append('  ' + tails(X[X.d < '2024'][f'f{h}'], f'{h:2d}d IS ') + ' || ' + tails(X[X.d >= '2024'][f'f{h}'], 'OOS'))
out.append('\n== control: same tickers, -5% days, no withdrawal')
for h in (5, 21, 63): out.append('  ' + tails(C[f'f{h}'], f'{h:2d}d'))
print('\n'.join(out)); open('engine/reports/guidance_withdrawal.txt', 'w').write('\n'.join(out) + '\n')
