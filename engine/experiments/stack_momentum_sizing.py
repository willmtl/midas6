"""Momentum as a sizing rule on the live stack: exposure hi when the signal is on, lo when off, signal at the close of
t-1. Signals: QQQ time-series momentum (L-day return > 0) and the stack's own trailing L-day return > 0 (strategy
momentum). Shortcut: scales the stack's daily return (no re-simulated options); upgrade to a real backtest if one wins.
Run in backend: PYTHONPATH=/app python engine/experiments/stack_momentum_sizing.py"""
import itertools, pandas as pd
from engine import data

r = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
q = data.bars('QQQ', start='2018-01-01').adj_close
sh = lambda x: x.mean() / x.std() * 252 ** .5
IS, OOS = slice(None, '2022-12-31'), slice('2023-01-01', None)
print(f'stack: all {sh(r):.2f} IS {sh(r[IS]):.2f} OOS {sh(r[OOS]):.2f}')
eq = (1 + r).cumprod()
rows = []
for src, L, (lo, hi) in itertools.product(('QQQ', 'stack'), (21, 63, 126, 252), ((0, 1), (0.5, 1), (0.5, 1.5), (1, 1.5))):
    m = (q / q.shift(L) - 1 if src == 'QQQ' else eq / eq.shift(L) - 1).reindex(r.index).shift(1)
    s = m > 0
    x = r * s.map({True: hi, False: lo}).where(m.notna(), 1.0)   # warm-up (no L-day history yet): plain stack, not 'off'
    rows.append(dict(rule=f'{src} {L}d on {hi} off {lo}', IS=sh(x[IS]), OOS=sh(x[OOS]), all=sh(x), on=s[m.notna()].mean()))
T = pd.DataFrame(rows).sort_values('IS', ascending=False).round(2); print(T.head(12).to_string(index=False))
