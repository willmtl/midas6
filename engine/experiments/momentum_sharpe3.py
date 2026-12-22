"""Search for a momentum trade with Sharpe ~3: momentum sleeves on the point-in-time top 30 S&P names
(engine/.cache/top30_sp_pit.json from top10_pit.py), standalone and beside the live stack
(engine/.cache/stack_equity.csv, 'A+3D take 4x, wait', 44.90 / 2.36 / -10.98). Signal at the close, held from that close (earns from the next session),
5 bp a side. Pick on IS 2020-03..2022 only, read OOS 2023+.
Run in backend: PYTHONPATH=/app python engine/experiments/momentum_sharpe3.py -> engine/reports/momentum_sharpe3.md"""
import json, itertools, numpy as np, pandas as pd
from engine import data

TOP = {pd.Timestamp(d): [k.replace('-', '.') for k in v] for d, v in json.load(open('engine/.cache/top30_sp_pit.json')).items()}
fresh = lambda b: b[(g := b.index.to_series().diff().dt.days > 20).cumsum() == g.sum()]
names = sorted({k for v in TOP.values() for k in v})
spy = data.bars('SPY', start='2017-06-01').adj_close
P = pd.DataFrame({k: fresh(data.bars(k, start='2017-06-01')).adj_close for k in names}).reindex(spy.index).ffill(limit=5)
M = pd.DataFrame(False, P.index, names)
for d, v in TOP.items():
    if d in M.index: M.loc[d, v] = True
R, rs = P.pct_change(), spy.pct_change()
stack = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change()
idx = stack.index[1:]
beta = R.rolling(252, min_periods=126).cov(rs).div(rs.rolling(252, min_periods=126).var(), axis=0)
res = R - beta.shift(1).mul(rs, axis=0)   # residual vs SPY with yesterday's beta

def sig(kind, L, s=21):   # momentum score at the close: raw return, residual sum, or residual sum over residual vol (skip s days)
    if kind == 'raw': return P.shift(s) / P.shift(L) - 1
    x = res.rolling(L - s).sum().shift(s)
    return x if kind == 'res' else x / res.rolling(L - s).std().shift(s)

def book(S, k, H, side):   # side 'long' (k best, minus SPY), 'ls' (k best minus k worst, beta-neutralised with SPY)
    r = S.where(M).rank(axis=1, ascending=False); n = M.sum(axis=1)
    w = r.le(k).astype(float).div(k)
    if side == 'ls': w = w - r.gt(n.sub(k), axis=0).astype(float).div(k)
    w = w.iloc[::H].reindex(P.index).ffill().shift(1).fillna(0)   # signal close, held from the next close
    hb = (w * beta.shift(1)).sum(axis=1)   # book beta, hedged with SPY
    gross = (w * R.fillna(0)).sum(axis=1) - hb * rs - w.diff().abs().sum(axis=1) * 5e-4
    return gross.reindex(idx).fillna(0)

sh = lambda r: r.mean() / r.std() * 252 ** .5
IS, OOS = slice('2020-03-03', '2022-12-31'), slice('2023-01-01', None)
rows = []
for kind, L, k, H, side in itertools.product(('raw', 'res', 'resz'), (63, 126, 252), (3, 5, 10), (5, 21), ('long', 'ls')):
    r = book(sig(kind, L), k, H, side)
    comb = {w: stack[idx] + w * r for w in (0.25, 0.5, 1.0, 2.0)}   # overlay: hedged sleeve needs margin, not cash
    best = max(((w, sh(c[IS])) for w, c in comb.items()), key=lambda t: t[1]); c = comb[best[0]]
    rows.append(dict(rule=f'{kind} L={L} k={k} H={H} {side}', sleeve_IS=sh(r[IS]), sleeve_OOS=sh(r[OOS]), corr=r.corr(stack),
                     w=best[0], comb_IS=best[1], comb_OOS=sh(c[OOS]), comb_all=sh(c)))
T = pd.DataFrame(rows).sort_values('comb_IS', ascending=False)
out = ['# Momentum sleeve search for Sharpe 3\n', f'Stack alone: all {sh(stack[idx]):.2f}, IS {sh(stack[IS]):.2f}, OOS {sh(stack[OOS]):.2f}. '
       'Sleeves are beta-hedged excess returns (long k best minus beta x SPY; long-short k best minus k worst, hedged), overlaid on the stack at weight w '
       '(picked IS). 5 bp a side. 108 variants: selection bias, read OOS.\n', T.round(2).to_string(index=False)]
open('engine/reports/momentum_sharpe3.md', 'w').write('\n'.join(out) + '\n'); print('\n'.join(out[:2])); print(T.head(15).round(2).to_string(index=False))
print(T.sort_values('sleeve_IS', ascending=False).head(8).round(2).to_string(index=False))
