"""Upper bound: hindsight max-Sharpe (tangency, any weights, shorts and leverage allowed) over the stack + the 17 cached
streams (combo_all_X). Fitted on the same window it is scored on, so no real portfolio of these streams can beat it."""
import numpy as np, pandas as pd, yfinance as yf
X = pd.read_parquet('engine/.cache/combo_all_X.parquet')
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change()
f = yf.download('BIL', start='2019-01-01', progress=False, auto_adjust=True)['Close'].squeeze().pct_change()
X.insert(0, 'stack', E - f.reindex(E.index).fillna(0)); X = X.dropna()
def tan(Z):
    m, S = Z.mean().values, Z.cov().values; w = np.linalg.solve(S, m); return np.sqrt(m @ w * 252), pd.Series(w / np.abs(w).sum(), Z.columns)
for n, Z in (('all', X), ('IS', X[:'2023']), ('OOS', X['2024':])):
    s, w = tan(Z); print(f"{n}: n {len(Z)} stack alone {Z['stack'].mean() / Z['stack'].std() * 252 ** .5:.2f} tangency {s:.2f} | top w", w.abs().nlargest(4).round(2).to_dict())
s, w = tan(X[:'2023']); o = X['2024':] @ w; print(f"IS-fit tangency scored OOS: {o.mean() / o.std() * 252 ** .5:.2f}")
