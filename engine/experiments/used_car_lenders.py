# List 11 #3: auto lenders after a large used-car price decline. Manheim index history is not public in bulk (Cox only
# publishes the latest months), so the proxy is BLS CPI used cars & trucks (FRED CUSR0000SETA02, SA), 3-month change,
# used from the first session on or after the 20th of the next month (release lag shortcut). Delinquency: FRED DRCLACBS
# (consumer-loan delinquency, all commercial banks, quarterly, used from 2 months after the quarter ends) rising vs the
# prior quarter. Lenders ALLY, CACC, COF equal weight (adjusted closes); signal = short, measured as the lenders' 21-session
# return minus XLF's (the broad financial ETF control). Large decline = 3m change in the bottom fifth of earlier months
# (past only, >= 36). Shares first; options only if it holds IS 2020-23 and OOS 2024+ and is not top-event driven.
# Output: engine/reports/used_car_lenders.txt
import numpy as np, pandas as pd
import engine.data as D
uc = np.log(D.fred('CUSR0000SETA02').resample('MS').last()).diff(3).dropna()
dq = D.fred('DRCLACBS').resample('QS').last().dropna()
dq_up = (dq.diff() > 0)
px = pd.concat({t: D.bars(t)['adj_close'] for t in ('ALLY', 'CACC', 'COF', 'XLF')}, axis=1)
px.index = pd.to_datetime(px.index).tz_localize(None).normalize(); px = px['2014':].dropna()
f = px.shift(-21) / px - 1
rel = f[['ALLY', 'CACC', 'COF']].mean(1) - f.XLF
rows = []
for d, x in uc.items():
    i = px.index.searchsorted(d + pd.DateOffset(months=1, days=19))
    if d + pd.DateOffset(months=1, days=19) < px.index[0] or i >= len(px) - 21: continue   # no bars yet (bars start 2019)
    a = px.index[i]
    q = dq_up[dq_up.index + pd.DateOffset(months=5) <= a]   # quarter start + 3 months end + 2 months lag
    rows.append(dict(m=d, d=a, uc=x, dq_up=bool(q.iloc[-1]) if len(q) else np.nan, rel=rel.iloc[i], lend=f[['ALLY', 'CACC', 'COF']].mean(1).iloc[i]))
R = pd.DataFrame(rows).set_index('m')
R['big'] = [np.nan if len(uc[:m]) < 37 else float(R.uc[m] <= uc[:m].iloc[:-1].quantile(.2)) for m in R.index]   # past-only fifths over the full CPI history
out = [f'months {len(R)} ({R.d.min():%Y-%m}..{R.d.max():%Y-%m}); used-car CPI 3m change median {R.uc.median():+.2%}; '
       f'lenders minus XLF 21d, all months median {R.rel.median():+.2%}']
for nm, sel in (('big decline', R.big == 1), ('big decline + delinquency up', (R.big == 1) & (R.dq_up == True)), ('other months', R.big == 0)):
    for p_, a, b in (('2019', '2019', '2019'), ('IS 2020-23', '2020', '2023'), ('OOS 2024+', '2024', '2030')):
        g = R[a:b][sel[a:b]]
        if not len(g): out.append(f'  {nm:30s} {p_:10s} n 0'); continue
        s = -g.rel * 100; top = s.abs().nlargest(max(1, len(s) // 10)).index
        out.append(f'  {nm:30s} {p_:10s} n {len(g):2d} short-vs-XLF sum {s.sum():+6.2f}pt median {s.median():+.2f} win {(s > 0).mean():.0%} '
                   f'ex-top10% {s.drop(top).sum():+6.2f} | lenders raw median {g.lend.median():+.2%} | months {", ".join(g.index.strftime("%y-%m")[:8])}')
out.append(f'rank corr(used-car 3m change, lenders-XLF 21d) IS {R["2020":"2023"].uc.rank().corr(R["2020":"2023"].rel.rank()):+.2f} '
           f'OOS {R["2024":].uc.rank().corr(R["2024":].rel.rank()):+.2f}')
print('\n'.join(out)); open('engine/reports/used_car_lenders.txt', 'w').write('\n'.join(out) + '\n')
