# Two tiny-n policy events, shares only (too few events for options): PJM capacity auction results (power producers
# vs XLU) and CMS final IPPS rule (hospital operators vs XLV). Window: close of the session before the release to the
# close of the session after it (release times are late afternoon / uncertain, so both sessions are counted). Each
# excess move is also scaled by the name's 2-session excess-return sd over the prior 250 sessions (z).
# Event dates and prices: PJM BRA reports and CMS fact sheets (see the .md reports). Output: engine/reports/policy_event_moves.txt
import numpy as np, pandas as pd
import engine.data as D
SETS = {
    'PJM': ('XLU', ['CEG', 'VST', 'TLN', 'NRG', 'PEG', 'EXC'], {   # release date: RTO $/MW-day, prior auction
        '2021-06-02': '50.00 vs 140.00', '2022-06-21': '34.13 vs 50.00', '2023-02-28': '28.92 vs 34.13',
        '2024-07-30': '269.92 vs 28.92', '2025-07-22': '329.17 cap vs 269.92', '2025-12-17': '333.44 cap vs 329.17',
        '2026-07-14': '325.00 cap vs 333.44'}),
    'CMS': ('XLV', ['HCA', 'THC', 'UHS', 'CYH'], {                 # final rule release: final vs proposed update (pp)
        '2020-09-02': '2.9 vs 3.1', '2021-08-02': '2.5 vs 2.8', '2022-08-01': '4.3 vs 3.2', '2023-08-01': '3.1 vs 2.8',
        '2024-08-01': '2.9 vs 2.6', '2025-07-31': '2.6 vs 2.4', '2026-07-31': '2.3 vs ?'}),
}
out = []
for name, (bench, names, ev) in SETS.items():
    b = D.bars(bench, '2019-01-01').adj_close
    out.append(f'== {name}: excess over {bench}, close before release -> close of the next session (2 sessions)')
    rows = []
    for d, note in ev.items():
        d = pd.Timestamp(d); line = []
        for t in names:
            s = D.bars(t, '2019-01-01').adj_close
            if s.index[0] > d - pd.Timedelta(days=400): line.append(f'{t} n/a'); continue
            x = (s.pct_change(2) - b.reindex(s.index).pct_change(2)).dropna()
            i = s.index.searchsorted(d)                 # release-day session (or next if a holiday)
            if i + 1 >= len(s): line.append(f'{t} n/a'); continue
            v = s.iloc[i + 1] / s.iloc[i - 1] - 1 - (b.asof(s.index[i + 1]) / b.asof(s.index[i - 1]) - 1)
            sd = x[x.index < s.index[i - 1]].tail(250).std()
            rows.append(dict(d=d, t=t, x=v, z=v / sd)); line.append(f'{t} {v:+.1%} (z {v / sd:+.1f})')
        out.append(f'  {d.date()} [{note}]  ' + '  '.join(line))
    R = pd.DataFrame(rows); E = R.groupby('d')[['x', 'z']].mean()
    out.append(f'  per-event basket mean z: ' + ', '.join(f'{d.date()} {z:+.1f}' for d, z in E.z.items()))
    for o, g in E.groupby(E.index >= '2024-01-01'):
        out.append(f'  {"OOS 2024+" if o else "IS 2020-23"}: events {len(g)}, basket excess median {g.x.median():+.2%}, |z| > 2 in {(g.z.abs() > 2).sum()}')
print('\n'.join(out))
open('engine/reports/policy_event_moves.txt', 'w').write('\n'.join(out) + '\n')
