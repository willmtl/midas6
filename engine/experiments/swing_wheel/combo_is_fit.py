# Sharpe 4 brute force, guarded: every overlay stream built in the search, weights fit on IS 2020-23 only (max Sharpe of
# stack + sum w_i * excess_i, 0 <= w_i <= 1), then judged on OOS 2024+. Shell shorts excluded (user rule).
import contextlib, io, numpy as np, pandas as pd
from engine.experiments import buyback_8k
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
R = R[~R.index.duplicated()]; r = E.pct_change().dropna(); f = rf.reindex(r.index).fillna(0)
X = {'rsi2': mr(BRD, R)[0], 'short QQQ': -R['QQQ'].fillna(0)}
with contextlib.redirect_stdout(io.StringIO()):
    b, _, _ = buyback_8k.main(-1, '"at-the-market offering"')
for cell, x in b.items(): X[f'atm short {cell}'] = x[~x.index.duplicated()] - .20 / 252
m = R['SPY'].fillna(0); Y = R.drop(columns='SPY').fillna(0)
be = (Y.rolling(60).cov(m).div(m.rolling(60).var(), axis=0)).shift(); res = (Y - be.mul(m, axis=0)).dropna(how='all')
z = res.rolling(10).sum(); z = z.sub(z.mean(1), axis=0); w = (-z).div(z.abs().sum(1), axis=0).fillna(0)
X['etf resid L10'] = (w.shift() * res).sum(1) - COST * w.diff().abs().sum(1)
X = pd.DataFrame({k: v.reindex(r.index).fillna(0) for k, v in X.items()})
X = X.sub(f, axis=0); X['short QQQ'] += 2 * f                                     # excess; short QQQ futures-style: -(q - rf)
sh = lambda x: x.mean() / x.std() * 252 ** .5
def stats(x):
    return " | ".join(f"{sh(x[a:b_] - f[a:b_]):5.2f} ex / {sh(x[a:b_]):5.2f} raw" for a, b_ in ((None, None), (None, '2023'), ('2024', None)))
IS, OOS = slice(None, '2023'), slice('2024', None)
print("streams: IS ex Sharpe / OOS ex Sharpe / corr to stack (IS)")
for c in X: print(f"  {c:26s} {sh(X[c][IS]):5.2f} {sh(X[c][OOS]):5.2f} {X[c][IS].corr(r[IS]):5.2f}")
wv = np.zeros(X.shape[1]); obj = lambda v: sh((r + X @ v)[IS] - f[IS])          # no scipy: coordinate ascent on a 0.05 grid
for _ in range(6):
    for i in range(len(wv)):
        wv[i] = max(np.arange(0, 1.01, .05), key=lambda g: obj(np.r_[wv[:i], g, wv[i + 1:]]))
wv = pd.Series(wv, X.columns).round(3); print("IS-fit weights:", wv[wv > 0].to_dict())
y = r + X @ wv.values
print("                         all ex / raw         | IS                       | OOS")
print("stack                   ", stats(r)); print("stack + IS-fit overlays ", stats(y))
eq = (1 + y).cumprod(); print(f"combo CAGR all {(eq.iloc[-1] ** (252 / len(y)) - 1) * 100:.2f}%, maxDD {(eq / eq.cummax() - 1).min() * 100:.2f}%")
need = 4 / sh(y[IS] - f[IS]); print(f"IS Sharpe would need x{need:.2f} improvement to reach 4")
