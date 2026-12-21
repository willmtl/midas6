"""Cross-sectional momentum on sector ETFs (11 SPDR sectors) and country ETFs (iShares), alone and beside the live stack.
Rank by past L-day return (skip 0 or 21), long top k (beta-hedged with SPY or long-short bottom k), rebalance every H sessions,
signal at close, held from next close, 5 bp a side. Picked IS 2020-03..2022, judged OOS 2023+; overlay weight picked IS.
Run in backend: PYTHONPATH=/app python engine/experiments/etf_rotation_momentum.py"""
import itertools, pandas as pd
from engine import data

U = {'sector': ('XLK', 'XLF', 'XLE', 'XLV', 'XLI', 'XLY', 'XLP', 'XLU', 'XLB', 'XLRE', 'XLC'),
     'country': ('EWJ', 'EWG', 'EWU', 'EWC', 'EWA', 'EWZ', 'EWW', 'EWY', 'EWT', 'EWH', 'EWS', 'EWQ', 'EWL', 'EWP', 'EWI', 'EWD', 'EWN', 'INDA', 'MCHI', 'EZA')}
spy = data.bars('SPY', start='2017-01-01').adj_close
stack = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
s2 = lambda x: x.mean() / x.std() * 252 ** .5
IS, OOS = slice('2020-03-02', '2022-12-31'), slice('2023-01-01', None)
print(f'stack {s2(stack[IS]):.2f} / {s2(stack[OOS]):.2f}')
for u, names in U.items():
    P = pd.DataFrame({k: data.bars(k, start='2017-01-01').adj_close for k in names}).reindex(spy.index)
    R, rs = P.pct_change(), spy.pct_change()
    res = {}
    for L, skip, k, H, side in itertools.product((21, 63, 126, 252), (0, 21), (2, 3), (5, 21), ('hedged', 'ls')):
        if skip >= L: continue
        m = (P.shift(skip) / P.shift(L) - 1).rank(axis=1, ascending=False)
        n = m.notna().sum(axis=1)
        w = m.le(k).astype(float) / k - (m.gt(n.sub(k), axis=0) & m.notna()).astype(float) / k * (side == 'ls')
        w = w.iloc[::H].reindex(P.index).ffill().shift(1).fillna(0)
        r = (w * R.fillna(0)).sum(axis=1) - w.diff().abs().sum(axis=1) * 5e-4
        if side == 'hedged': r = r - rs.fillna(0)
        res[L, skip, k, H, side] = r.reindex(stack.index).fillna(0)
    tab = pd.DataFrame({key: (s2(v[IS]), s2(v[OOS])) for key, v in res.items()}, index=['IS', 'OOS']).T.sort_values('IS', ascending=False)
    print(f'\n{u}: top 8 by IS (L, skip, k, H, side)'); print(tab.head(8).round(2).to_string())
    print(f'{len(tab)} sleeves, IS>0.5 and OOS>0.5: {((tab.IS > .5) & (tab.OOS > .5)).sum()}, OOS>1: {(tab.OOS > 1).sum()}')
    best = res[tab.index[0]]
    grid = {w: stack + w * best for w in (.25, .5, 1, 2)}
    w = max(grid, key=lambda w: s2(grid[w][IS])); x = grid[w]
    print(f'overlay stack + {w} x best: IS {s2(x[IS]):.2f} OOS {s2(x[OOS]):.2f} all {s2(x):.2f}')
