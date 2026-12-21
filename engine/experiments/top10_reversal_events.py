"""When does a big move in a top-10 S&P stock reverse? Event study on the point-in-time top 10 S&P names
(engine/.cache/top10_sp_pit.json from top10_pit.py). Event: past-L excess return over SPY beyond +-X at the close of t;
one event per name per L sessions (no overlap). Path: cumulative excess vs SPY from the close of t+1 (next-close entry)
to day d; 'day 0' = close t -> close t+1 (the move you miss by entering next close).
Run in backend: PYTHONPATH=/app python engine/experiments/top10_reversal_events.py -> engine/reports/top10_reversal_events.md"""
import json, numpy as np, pandas as pd
from engine import data

TOP = {pd.Timestamp(d): [k.replace('-', '.') for k in v] for d, v in json.load(open('engine/.cache/top10_sp_pit.json')).items()}
fresh = lambda b: b[(g := b.index.to_series().diff().dt.days > 20).cumsum() == g.sum()]   # ticker reused: bars after the last gap
names = sorted({k for v in TOP.values() for k in v})
spy = data.bars('SPY', start='2017-06-01').adj_close
P = pd.DataFrame({k: fresh(data.bars(k, start='2017-06-01')).adj_close for k in names}).reindex(spy.index).ffill(limit=5)
M = pd.DataFrame(False, P.index, names)
for d, v in TOP.items():
    if d in M.index: M.loc[d, v] = True
DAYS, N = (0, 1, 2, 3, 5, 10, 15, 20, 30, 40, 60), 60
lr = np.log(P).diff().sub(np.log(spy).diff(), axis=0)   # daily log excess vs SPY
pos = {d: i for i, d in enumerate(P.index)}

def events(L, X):   # (date, name, past excess) for past-L excess beyond X (sign of X = side), de-clustered per name
    past = (P / P.shift(L)).div(spy / spy.shift(L), axis=0) - 1
    hit = (past >= X if X > 0 else past <= X) & M
    out = []
    for k in names:
        last = -10 ** 9
        for d in hit.index[hit[k]]:
            if pos[d] - last >= L and pos[d] + 1 + N < len(P): out.append((d, k, past.at[d, k])); last = pos[d]
    return out

def path(d, k):   # cumulative excess % at each DAYS offset (0 = t -> t+1, d>0 = t+1 -> t+1+d)
    i, c = pos[d], lr[k].values
    return [(np.exp(c[i + 1]) - 1) * 100 if x == 0 else (np.exp(np.nansum(c[i + 2:i + 2 + x])) - 1) * 100 for x in DAYS]

out = ['# Top-10 S&P: when does a big move reverse?\n',
       'Cumulative excess return vs SPY, % (day 0 = signal close -> entry close; day d = entry close -> d sessions later). '
       'One event per name per L sessions. IS = 2019-22, OOS = 2023+. Peak day = day (1..60) where the median path is furthest '
       'in the reversal direction.\n']
for L, X in ((5, -.05), (5, -.10), (5, .05), (5, .10), (20, -.10), (20, -.20), (20, .10), (20, .20)):
    ev = events(L, X)
    if len(ev) < 5: out.append(f'\n## {L}d excess {X:+.0%}: {len(ev)} events, skipped\n'); continue
    T = pd.DataFrame([path(d, k) for d, k, _ in ev], columns=DAYS, index=pd.MultiIndex.from_tuples([(d, k) for d, k, _ in ev]))
    full = pd.DataFrame([[(np.exp(np.nansum(lr[k].values[pos[d] + 2:pos[d] + 2 + x])) - 1) * 100 for x in range(1, N + 1)] for d, k, _ in ev])
    rev = -np.sign(X)   # reversal direction: up after a drop, down after a rally
    peak = int((full.median() * rev).idxmax()) + 1
    out.append(f'\n## {L}d excess {X:+.0%}: {len(ev)} events ({", ".join(f"{k} {v}" for k, v in T.index.get_level_values(1).value_counts().head(6).items())}), median peak day {peak} ({full.median()[peak - 1]:+.2f}%)\n')
    out.append('| group | n | ' + ' | '.join(f'd{x}' for x in DAYS) + ' |\n|' + '---|' * (len(DAYS) + 2))
    d0 = T.index.get_level_values(0); nm = T.index.get_level_values(1)
    big = T[N].abs() >= T[N].abs().quantile(.9)   # the 10% largest day-60 outcomes, either way
    for lbl, m in (('mean', None), ('median', None), ('win (reversal)', None), ('IS median', d0 < '2023'), ('OOS median', d0 >= '2023'),
                   ('ex-NVDA median', nm != 'NVDA'), ('ex-top-10% mean', ~big)):
        g = T if m is None else T[m]
        v = (g * rev > 0).mean() * 100 if lbl.startswith('win') else g.mean() if 'mean' in lbl else g.median()
        out.append(f'| {lbl} | {len(g)} | ' + ' | '.join(f'{x:.0f}%' if lbl.startswith('win') else f'{x:+.2f}' for x in v) + ' |')
open('engine/reports/top10_reversal_events.md', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out))
