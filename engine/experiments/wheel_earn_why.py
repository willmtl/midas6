"""Why the QQQ wheel earns more with the mega-cap earnings skip: every put of the no-skip wheel split by whether it was
sold inside a skip window (AAPL/MSFT/NVDA/AMZN/META/GOOGL report within 10 days): premium, QQQ move to expiry, outcome;
then the daily log-return gap no-skip minus skip by year and by window / held / cash state, and the biggest gap stretches."""
import numpy as np
import pandas as pd
from engine.experiments.wheel import wheel, rules, earnings_block
from engine.experiments.wheel_held_spread import bt, sess, S

blk = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_627)
(es, ls), (en, ln) = (wheel(bt, 'QQQ', puts=~blk, **base)[:2], wheel(bt, 'QQQ', **base)[:2])
es, en = es.reindex(sess).ffill(), en.reindex(sess).ffill()
rows = []
for i, l in enumerate(ln):
    if l[1] != 'sold P':
        continue
    d, k, bid, x = l[0], l[2], l[3], pd.Timestamp(l[4])
    if x > sess[-1]:   # expiry past the data: not settled
        continue
    nxt = next((m[1] for m in ln[i + 1:] if m[1] in ('assigned', 'rolled', 'sold P', 'sold C')), 'end')
    xs = sess[sess <= x][-1]
    prv = sess[max(sess.get_loc(d) - 1, 0)]
    rows.append(dict(d=d, win=bool(blk[prv]), prem=bid / k * 100, move=(S[xs] / S[d] - 1) * 100,
                     out=nxt if nxt in ('assigned', 'rolled') else 'expired', loss=max(k - S[xs], 0) / k * 100))
r = pd.DataFrame(rows)
print('puts of the no-skip wheel, by skip window at sale')
for w, g in r.groupby('win'):
    print(f"  {'in window ' if w else 'outside   '} n {len(g):3d} premium {g.prem.mean():.2f}% of strike | QQQ to expiry mean {g.move.mean():+.2f}% "
          f"median {g.move.median():+.2f}% sd {g.move.std():.2f} | assigned {(g.out == 'assigned').mean():.0%} rolled {(g.out == 'rolled').mean():.0%} "
          f"| ITM depth mean {g.loss.mean():.2f}% | premium - ITM {(g.prem - g.loss).mean():+.2f}%")
gap = np.log(en).diff().fillna(0) - np.log(es).diff().fillna(0)
held_s = pd.Series(False, sess); sh = False
for l in ls:
    if l[1] in ('assigned', 'called away'):
        held_s[l[0]:] = l[1] == 'assigned'
print(f"total log gap no-skip minus skip {gap.sum() * 100:+.1f} pts")
print('by year: ' + ' '.join(f"{y} {v * 100:+.1f}" for y, v in gap.groupby(sess.year).sum().items()))
st = np.where(blk & ~held_s, 'skip version in cash (window)', np.where(held_s, 'skip version holds shares', 'skip version flat/put, no window'))
print('by state of the skip wheel: ' + ' | '.join(f"{k} {v * 100:+.1f} pts ({(st == k).sum()} days)" for k, v in gap.groupby(st).sum().items()))
m = gap.rolling(21).sum()
print('worst 21-day gap windows (end, pts):')
seen = []
for d, v in m.sort_values().items():
    if all(abs((d - s).days) > 40 for s in seen):
        seen.append(d); print(f"  {d.date()} {v * 100:+.1f} | QQQ 21d {(S[d] / S[sess[sess.get_loc(d) - 21]] - 1) * 100:+.1f}%")
    if len(seen) == 8:
        break
