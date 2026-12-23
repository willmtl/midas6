"""combo_is_fit with weights 0..3 instead of 0..1 (its rsi2 weight sat at the 1.0 cap). Streams from combo_all's cache
(excess over bills), original 9 streams only, then all 17. IS-only fit, 0.1 grid; bills = BIL (yfinance)."""
import numpy as np, pandas as pd, yfinance as yf
X = pd.read_parquet('engine/.cache/combo_all_X.parquet')
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
r = E.pct_change().reindex(X.index).fillna(0)
f = yf.download('BIL', start='2017-01-01', progress=False, auto_adjust=True)['Close'].squeeze().pct_change().reindex(X.index).fillna(0)
sh = lambda x: x.mean() / x.std() * 252 ** .5
IS = slice(None, '2023')
def fit(cols, hi):
    Z = X[cols].values; e = (r - f).values; m = np.asarray(X.index.year <= 2023); w = np.zeros(len(cols))
    obj = lambda v: sh(pd.Series((e + Z @ v)[m]))
    for _ in range(6):
        for i in range(len(w)):
            w[i] = max(np.arange(0, hi + 1e-9, .1), key=lambda g: obj(np.r_[w[:i], g, w[i + 1:]]))
    return pd.Series(w, cols)
base = [c for c in X.columns if c.startswith(('rsi2', 'short QQQ', 'atm', 'etf resid'))]
for name, cols in (('9 streams', base), ('all streams', list(X.columns))):
    for hi in (1, 3):
        w = fit(cols, hi); y = (r - f) + X[cols] @ w; eq = (1 + y + f).cumprod()
        print(f"{name} cap {hi}: ex all {sh(y):.2f} IS {sh(y[:'2023']):.2f} OOS {sh(y['2024':]):.2f}; CAGR {(eq.iloc[-1]**(252/len(y))-1)*100:.2f}% maxDD {(eq/eq.cummax()-1).min()*100:.2f}%; w {w[w>0].round(1).to_dict()}")
y = r - f; print(f"stack: ex all {sh(y):.2f} IS {sh(y[:'2023']):.2f} OOS {sh(y['2024':]):.2f}")
