"""Cross-sectional seasonality in country ETFs and its front-run (video yNsWPmTiFlQ, Quantpedia "Front running in
international ETFs": rank countries by their past same-calendar-month returns; investors who front-run the pattern
shift it a month earlier, so ranking month t on the history of month t+1 may work better). 20 iShares country ETFs,
month-end adj_close. Signal for month m: mean return of calendar month m (classic) or m+1 (front-run) over the prior
up-to-10 years (at least 5). Long top 4 vs bottom 4, and top 4 vs the equal-weight panel, monthly. [all | <=2012 | 2013+],
split tails: mean, median, mean without the best 5 months, t."""
import numpy as np
import pandas as pd
from engine import data

TK = ['EWA', 'EWC', 'EWD', 'EWG', 'EWH', 'EWI', 'EWJ', 'EWK', 'EWL', 'EWN', 'EWO', 'EWP', 'EWQ', 'EWS', 'EWU', 'EWW',
      'EWZ', 'EWT', 'EWY', 'EZA']
P = pd.DataFrame({t: data.bars(t, '1997-01-01')['adj_close'] for t in TK}).resample('ME').last()
R = P.pct_change().iloc[1:]
out = [__doc__.split('\n')[0], f"{R.index[0]:%Y-%m}..{R.index[-1]:%Y-%m}, names per month {R.notna().sum(1).median():.0f}"]


def signal(lead):
    S = pd.DataFrame(index=R.index, columns=R.columns, dtype=float)
    for i, d in enumerate(R.index):
        past = [i - 12 * k + lead for k in range(1, 11) if i - 12 * k + lead >= 0 and 12 * k - lead >= 1]
        if len(past) >= 5:
            S.iloc[i] = R.iloc[past].mean()
    return S          # S at row i ranks month i using only months before i


for nm, lead in (('classic (same month)', 0), ('front-run (next month)', 1)):
    S = signal(lead)
    rk = S.rank(axis=1)
    n = S.notna().sum(1)
    top = R.where(rk.gt(n - 4, axis=0)).mean(1)
    bot = R.where(rk.le(4)).mean(1)
    ew = R.where(S.notna()).mean(1)
    ok = n >= 10
    out.append(nm)
    for k, x in (('top4 - bottom4', top - bot), ('top4 - EW', top - ew)):
        x = x[ok].dropna()
        cells = []
        for s in (x, x[:'2012'], x['2013':]):
            cells.append(f"{s.mean()*100:+.2f}/{s.median()*100:+.2f}/{s.drop(s.nlargest(5).index).mean()*100:+.2f} "
                         f"t {s.mean() / s.std() * np.sqrt(len(s)):+.1f} n {len(s)}")
        out.append(f"  {k:15s} " + ' | '.join(cells))
txt = '\n'.join(out)
print(txt)
open('engine/reports/country_seasonality.txt', 'w').write(txt + '\n')
