# List 12 #73: yen after a confirmed MoF intervention vs similar yen jumps without one. Intervention days are hard-coded
# from the MoF daily table (mof.go.jp .../feio/foreign_exchange_intervention_operations.csv, yen-buying days since
# 2019). Confirmation: 2022-09-22 was announced the same Tokyo evening (before the US open); the others were confirmed
# by the month-end monthly release (~19:00 JST = before the US open of the last business day of the month).
# Entries at the FXY US open: (a) the first session after the intervention day (market already suspects it),
# (b) the confirmation day. Control: FXY up >= 1.5% close to close with no intervention within 10 sessions, entry at the
# next open. Hold 5 and 21 sessions, long FXY (yen up). Prints only.
import numpy as np, pandas as pd
import engine.data as data

DAYS = ['2022-09-22', '2022-10-21', '2024-04-29', '2024-05-01', '2024-07-11', '2024-07-12',
        '2026-04-30', '2026-05-04', '2026-05-06', '2026-07-30', '2026-07-31', '2026-08-03']
CONF = {'2022-09-22': '2022-09-22', '2022-10-21': '2022-10-31', '2024-04-29': '2024-05-31', '2024-05-01': '2024-05-31',
        '2024-07-11': '2024-07-31', '2024-07-12': '2024-07-31', '2026-04-30': '2026-04-30', '2026-05-04': '2026-05-29',
        '2026-05-06': '2026-05-29', '2026-07-30': '2026-07-31', '2026-07-31': '2026-07-31', '2026-08-03': '2026-08-31'}
b = data.bars('FXY', start='2019-01-01'); b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
o, c = b.open, b.close
idx = c.index

def fwd(i, h):
    return (c.iloc[i + h - 1] / o.iloc[i] - 1) * 100 if i + h - 1 < len(idx) else np.nan

iv = pd.DatetimeIndex(DAYS)
ivpos = idx.searchsorted(iv)
rows = []
seen_ep = set()
for d, p in zip(iv, ivpos):
    ep = (d.year, d.month if d.month not in (5, 8) else d.month - 1)   # clusters spanning a month end = one episode
    first = ep not in seen_ep; seen_ep.add(ep)
    jc = (c.iloc[p] / c.iloc[p - 1] - 1) * 100
    pc = idx.searchsorted(pd.Timestamp(CONF[d.strftime('%Y-%m-%d')]))
    pc = max(pc, p + 1) if CONF[d.strftime('%Y-%m-%d')] != d.strftime('%Y-%m-%d') else pc
    rows.append({'day': d.date(), 'first_of_episode': first, 'jump_%': round(jc, 2),
                 'next_5': fwd(p + 1, 5), 'next_21': fwd(p + 1, 21), 'conf_5': fwd(pc, 5), 'conf_21': fwd(pc, 21)})
R = pd.DataFrame(rows)
ret = c.pct_change() * 100
near = np.zeros(len(idx), bool)
for p in ivpos: near[max(0, p - 10):p + 11] = True
ctl = [i for i in range(1, len(idx) - 1) if ret.iloc[i] >= 1.5 and not near[i]]
C = pd.DataFrame({'day': idx[ctl].date, 'jump_%': ret.iloc[ctl].round(2).values,
                  'next_5': [fwd(i + 1, 5) for i in ctl], 'next_21': [fwd(i + 1, 21) for i in ctl]})
out = ['FXY long, % from the US open; intervention days (MoF):', R.round(2).to_string(index=False), '']
E = R[R.first_of_episode]
for name, g in (('intervention, first day of each episode', E), ('intervention, all days', R), ('control jumps >= 1.5%, no intervention', C)):
    out.append(f'{name:42s} n {len(g):3d} | next_5 median {g.next_5.median():+.2f} up {(g.next_5 > 0).mean():.0%} | next_21 median {g.next_21.median():+.2f} up {(g.next_21 > 0).mean():.0%}'
               + (f' | conf_5 median {g.conf_5.median():+.2f} conf_21 median {g.conf_21.median():+.2f} up {(g.conf_21 > 0).mean():.0%}' if 'conf_5' in g else ''))
out.append('control by period: ' + ' | '.join(f'{k} n {len(g)} next_21 median {g.next_21.median():+.2f} up {(g.next_21 > 0).mean():.0%}'
                                              for k, g in C.groupby(np.where(pd.to_datetime(C.day) < '2024', 'IS 2019-23', 'OOS 2024+'))))
print('\n'.join(out))
