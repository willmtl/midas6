# Net opposing orders across sleeves (docs/things_to_try.md:195): every option order of the live stack 'A+3D take 4x,
# wait' (wheel puts/calls, A put spread, H monthly put spread, 3x D double calendar) from stack_orders_dump.py. Crossed =
# same session, same contract (right, strike, expiry), opposite sides, different sleeves: an internal cross saves both
# half-spreads (= one full spread x 100 per crossed contract) plus 2 x $0.65 fees. Also counted: near misses (same
# session, right and expiry, strike within $2) and contracts held long by one sleeve and short by another (position
# overlap). The swing sleeve trades stock only: no option overlap with the stack.
# Output: engine/reports/stack_netting.txt
import pickle, numpy as np, pandas as pd
O = pd.read_parquet('engine/.cache/studies/stack_orders.parquet')
Z = pickle.load(open('engine/.cache/studies/stack_ns.pkl', 'rb'))   # written by stack_orders_dump.py (own cache)
Q, legs = Z['Q'], Z['legs']
out = [f"orders {len(O)}: " + ', '.join(f'{k} {v}' for k, v in O.groupby('sleeve').size().items()),
       f"sessions with orders from 2+ sleeves {(O.groupby('d').sleeve.nunique() > 1).sum()} of {O.d.nunique()}"]
m = O.merge(O, on=['d', 'right', 'K', 'X'], suffixes=('', '_o'))
x = m[(m.sleeve < m.sleeve_o) & (m.side != m.side_o)].copy()
x['q'] = np.minimum(x.n, x.n_o)
sp = [Q.get((r.d, r.right, r.K, r.X), (np.nan, np.nan)) for r in x.itertuples()]
x['spread'] = [a - b for b, a in sp]
x['save'] = x.q * (100 * x.spread.fillna(0.05) + 2 * 0.65)
out.append(f"exact crosses {len(x)}, contracts {x.q.sum():.1f}, savings ${x.save.sum():,.0f} "
           f"(IS 2020-23 ${x[x.d < '2024'].save.sum():,.0f}, OOS 2024+ ${x[x.d >= '2024'].save.sum():,.0f})")
if len(x): out.append(x.groupby(['sleeve', 'sleeve_o']).agg(n=('q', 'size'), contracts=('q', 'sum'), save=('save', 'sum')).to_string())
same = m[(m.sleeve < m.sleeve_o) & (m.side == m.side_o)]
out.append(f"same-contract same-side orders across sleeves (no netting, could share one order) {len(same)}")
nm = O.merge(O, on=['d', 'right', 'X'], suffixes=('', '_o'))
nm = nm[(nm.sleeve < nm.sleeve_o) & (nm.side != nm.side_o) & ((nm.K - nm.K_o).abs() <= 2)]
out.append(f"near misses (strike within $2, same expiry, opposite side) {len(nm)}: " +
           ', '.join(f"{a}/{b} {c}" for (a, b), c in nm.groupby(['sleeve', 'sleeve_o']).size().items()))
# position overlap: one sleeve long, another short the same contract on the same session
P = pd.DataFrame(legs, columns=['sleeve', 'right', 'K', 'X', 'q', 'a', 'b'])
pos = {}
for r in P.itertuples():
    pos.setdefault((r.right, r.K, pd.Timestamp(r.X)), []).append(r)
ov = 0
for k, rs in pos.items():
    for i, u in enumerate(rs):
        for w in rs[i + 1:]:
            if u.sleeve != w.sleeve and np.sign(u.q) != np.sign(w.q) and max(u.a, w.a) < min(u.b, w.b): ov += 1
out.append(f"opposite positions in the same contract held by two sleeves at once: {ov} pairs")
dX = O.groupby('sleeve').apply(lambda h: (h.X - h.d).dt.days.median())
out.append('median days to expiry at order: ' + ', '.join(f'{k} {v:.0f}' for k, v in dX.items()))
print('\n'.join(out)); open('engine/reports/stack_netting.txt', 'w').write('\n'.join(out) + '\n')
