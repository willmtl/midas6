# Restart after a major strike ends (List 9 #8). Hand-listed from public reporting (verify before reuse): the session
# the ratification vote result was public (after-hours results -> next session). One event per strike per company.
# Producer and exposed suppliers: first jump = ratification-session move; follow-through = next open to +5/21/63 sessions,
# minus SPY. Option repricing was not tested (n too small). Output: engine/reports/strike_end.txt
import pandas as pd
from engine.experiments.list9.ev import bars, fwd, tails
EV = [('2019-10-28', 'GM', 'UAW-GM 2019 ratified 10-25 (Fri after close)', ['LEA', 'BWA', 'APTV', 'AXL', 'ADNT', 'MGA']),
      ('2021-11-17', 'DE', 'UAW-Deere ratified 11-17 (evening) -> 11-18', ['AGCO', 'CNH']),
      ('2023-11-20', 'F', 'UAW-Ford ratified 11-17 (Fri)', ['LEA', 'BWA', 'APTV', 'AXL', 'ADNT', 'MGA']),
      ('2023-11-20', 'STLA', 'UAW-Stellantis ratified 11-18', []),
      ('2023-12-01', 'GM', 'UAW-GM ratified 11-30 (evening)', []),
      ('2024-11-05', 'BA', 'IAM-Boeing ratified 11-04 (evening)', ['SPR', 'HXL', 'HWM', 'DCO', 'ATRO']),
      ('2021-12-22', 'K', 'BCTGM-Kellogg ratified 12-21', []),
      ('2008-11-03', 'BA', 'IAM-Boeing 2008 ratified 11-02 (Sun)', ['SPR', 'HXL'])]
out, rows = ['minus SPY; day = ratification session (open-to-close jump from prior close not separated)'], []
for d, tk, what, sup in EV:
    for t in [tk] + sup:
        b = bars(t)
        if b is None: out.append(f'  no bars {t}'); continue
        i = b.index.searchsorted(pd.Timestamp(d))
        if i >= len(b) or b.index[i] - pd.Timestamp(d) > pd.Timedelta(days=4): out.append(f'  {t} {d}: outside bars'); continue
        day = b.close.iloc[i] / b.close.iloc[i - 1] - 1
        rows.append(dict(d=d, t=t, role='producer' if t == tk else 'supplier', what=what, day=day,
                         **{f'f{h}': fwd(b, i + 1, h) for h in (5, 21, 63)}))
R = pd.DataFrame(rows); R.to_csv('engine/reports/strike_end_rows.csv', index=False)
for _, x in R.iterrows():
    out.append(f'{x.d} {x.t:5s} {x.role:8s} day {x.day:+6.1%} | 5d {x.f5:+6.1%} 21d {x.f21:+6.1%} 63d {x.f63:+6.1%} | {x.what}')
for role in ('producer', 'supplier'):
    g = R[R.role == role]
    if role == 'supplier': g = g.groupby('d')[['f5', 'f21', 'f63']].mean()   # one row per strike
    for h in (5, 21, 63): out.append(f'{role} {h:2d}d ' + tails(g[f'f{h}'], ''))
print('\n'.join(out)); open('engine/reports/strike_end.txt', 'w').write('\n'.join(out) + '\n')
