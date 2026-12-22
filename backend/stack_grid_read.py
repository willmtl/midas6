"""Leg-size grid on the live stack alone (calendar count c, held spread a, put spread m), wheel with main's bug fixes."""
import numpy as np, pandas as pd
import sys
G = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else '/app/engine/.cache/stack_grid.csv', index_col=0, parse_dates=True)
def st(y):
    e = (1 + y).cumprod()
    return (e.iloc[-1] ** (252 / len(y)) - 1) * 100, (e / e.cummax().clip(lower=1) - 1).min() * 100, y.mean() / y.std() * np.sqrt(252)
rows = []
for nm in G:
    r = G[nm].pct_change().fillna(0)
    rows.append([nm] + [v for sl in (slice(None), slice(None, '2023-12-31'), slice('2024-01-01', None), slice('2021-01-01', None)) for v in st(r[sl])])
T = pd.DataFrame(rows, columns=['nm'] + [f'{p}{m}' for p in ('all', 'is', 'oos', '21') for m in ('cagr', 'dd', 'sh')]).set_index('nm').round(2)
pd.set_option('display.width', 250)
print(T.sort_values('issh', ascending=False).to_string())
