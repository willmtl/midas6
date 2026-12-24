# USO roll: do the rolled WTI maturities move unusually during USO's transfer and reverse afterwards? No futures curve on
# disk, so the ETF-level test: USO (front-heavy) minus USL (12-month strip) daily return, on USO's prospectus roll days
# (4 sessions starting 10 sessions before the WTI front contract's last trade: 3 sessions before the 25th, or before the
# last session before the 25th when the 25th is not a session) vs the 5 sessions after the roll vs all other days.
# USO's rule changed in April 2020 (holdings spread across months), so 2008-2020-03 is the mechanism check and
# 2020-04+ (IS 2020-04..2023, OOS 2024+) the tradable one. Output: engine/reports/uso_roll_window.txt
import numpy as np, pandas as pd
import engine.data as D
U, L = D.bars('USO', '2008-01-01').adj_close, D.bars('USL', '2008-01-01').adj_close
X = pd.concat([U, L], axis=1, keys=['U', 'L']).dropna(); CAL = X.index
s = (X.U.pct_change() - X.L.pct_change()).dropna() * 1e4   # bp
tag = pd.Series('other', index=s.index)
for m in pd.period_range(CAL[0], CAL[-1], freq='M'):
    d25 = CAL[(CAL <= pd.Timestamp(m.year, m.month, 25))]
    if not len(d25) or d25[-1].to_period('M') != m: continue
    k = CAL.get_loc(d25[-1]) - (3 if d25[-1].day == 25 else 3)   # last trade ~3 sessions before the 25th
    if k - 10 < 0 or k + 1 >= len(CAL): continue
    roll, after = CAL[k - 10:k - 6], CAL[k - 6:k - 1]
    tag[tag.index.isin(roll)] = 'roll'; tag[tag.index.isin(after) & (tag == 'other')] = 'after'
out = ['USO - USL daily return, bp; roll = 4 prospectus roll sessions, after = the next 5 sessions']
def line(n, x):
    t = x.mean() / x.std() * len(x) ** .5; top = x.abs().nlargest(max(1, len(x) // 50)).index
    return f'  {n:5s} n {len(x):5d} mean {x.mean():+6.2f} median {x.median():+6.2f} t {t:+5.2f} | ex top2% |x| mean {x.drop(top).mean():+6.2f}'
for name, a, b in (('2008-2020-03 (old rule)', '2008', '2020-03-31'), ('2020-04..2023 IS', '2020-04-01', '2023-12-31'),
                   ('2020-05..2023 IS ex Apr-2020', '2020-05-01', '2023-12-31'), ('2024+ OOS', '2024-01-01', '2026-12-31')):
    out.append(f'\n== {name}')
    for g in ('roll', 'after', 'other'):
        x = s[a:b][tag[a:b] == g]; out.append(line(g, x))
    # per-month sum over the roll window vs the after window: does the after window reverse the roll?
    r = s[a:b][tag[a:b] == 'roll'].groupby(s[a:b][tag[a:b] == 'roll'].index.to_period('M')).sum()
    f = s[a:b][tag[a:b] == 'after'].groupby(s[a:b][tag[a:b] == 'after'].index.to_period('M')).sum()
    j = pd.concat([r, f], axis=1, keys=['roll', 'after']).dropna()
    out.append(f'  months {len(j)}: corr(roll sum, after sum) {j.roll.corr(j.after):+.2f}; after when roll < 0: median {j.after[j.roll < 0].median():+.1f}, '
               f'when roll > 0: median {j.after[j.roll > 0].median():+.1f}')
print('\n'.join(out)); open('engine/reports/uso_roll_window.txt', 'w').write('\n'.join(out) + '\n')
