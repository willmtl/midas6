# Dollar sleeve: does UUP protect the stack? Underlying check before pricing call spreads: UUP's return in the stack's
# worst weeks / months (bottom 10%) and in SPY's, IS 2020-23 vs OOS 2024+, and the blend (1-w) stack + w UUP vs
# (1-w) stack + w T-bills (same cash). Stack = equity curve in stack_ns.pkl (stack_orders_dump.py).
# Output engine/reports/uup_dollar_sleeve.txt
import pickle, numpy as np, pandas as pd
from engine import data
z = pickle.load(open('engine/.cache/studies/stack_ns.pkl', 'rb'))   # our own dump (swing_wheel/stack_orders_dump.py)
st = z['e'].pct_change().dropna()
uup = data.bars('UUP', '2019-01-01').adj_close.pct_change().reindex(st.index).fillna(0)
spy = data.bars('SPY', '2019-01-01').adj_close.pct_change().reindex(st.index).fillna(0)
tb = (z['rate'].reindex(st.index).ffill().fillna(0) / 252)
D = pd.DataFrame(dict(st=st, uup=uup, spy=spy, tb=tb))
out = [f'{D.index[0].date()}..{D.index[-1].date()}  corr daily UUP~stack {D.uup.corr(D.st):+.2f}, UUP~SPY {D.uup.corr(D.spy):+.2f}']
for f, lab in (('W-FRI', 'week'), ('ME', 'month')):
    P = (1 + D).resample(f).prod() - 1
    for half, g in (('IS', P[:'2023']), ('OOS', P['2024':])):
        for col in ('st', 'spy'):
            bad = g[g[col] <= g[col].quantile(0.10)]
            out.append(f'{lab:5s} {half:3s} worst 10% of {col:3s} (n{len(bad)}, mean {bad[col].mean()*100:+.2f}%): UUP median {bad.uup.median()*100:+.2f}% '
                       f'mean {bad.uup.mean()*100:+.2f}% up {(bad.uup > 0).mean():.0%} | all {lab}s UUP median {g.uup.median()*100:+.2f}%')
def stats(r):
    a = (1 + r).prod() ** (252 / len(r)) - 1; xs = r - D.tb.reindex(r.index)
    return f'{a*100:5.1f}% Sh {r.mean()/r.std()*np.sqrt(252):.2f} xsSh {xs.mean()/xs.std()*np.sqrt(252):.2f} DD {((1+r).cumprod()/(1+r).cumprod().cummax()-1).min()*100:+.1f}'
for w in (0.0, 0.05, 0.10, 0.20):
    for alt in ('uup', 'tb'):
        b = (1 - w) * D.st + w * D[alt]
        out.append(f'w {w:.2f} {alt:3s}: all {stats(b)} | IS {stats(b[:"2023"])} | OOS {stats(b["2024":])}')
print('\n'.join(out)); open('engine/reports/uup_dollar_sleeve.txt', 'w').write('\n'.join(out) + '\n')
