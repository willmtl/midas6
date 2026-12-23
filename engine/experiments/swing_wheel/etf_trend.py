# Sharpe 4 brute force: managed-futures trend proxy on asset-class ETFs (no futures data bought). Time-series momentum:
# sign of the past 252-day (and 63-day) return, each asset vol-targeted to 10%/yr on 63-day vol, long or short, rebalanced
# weekly, 5 bp/side, short borrow 1%/yr. Judged as an excess-return overlay on the stack, IS 2020-23 / OOS 2024+.
import numpy as np, pandas as pd
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
TK = ['SPY', 'QQQ', 'IWM', 'EFA', 'EEM', 'TLT', 'IEF', 'SHY', 'LQD', 'HYG', 'TIP', 'GLD', 'SLV', 'DBC', 'USO', 'UNG', 'DBA', 'UUP', 'FXE', 'FXY', 'FXF', 'VNQ']
A = {}
for tk in TK:
    try: A[tk] = tr(tk)
    except Exception as e: print(tk, "missing", type(e).__name__)
A = pd.DataFrame(A); A = A[~A.index.duplicated()].sort_index()['2006':]
print(f"{A.shape[1]} ETFs, {A.index[0]:%Y-%m-%d} to {A.index[-1]:%Y-%m-%d}")
r = E.pct_change().dropna(); f = rf.reindex(A.index).ffill().fillna(0)
ex = A.sub(f, axis=0)
sh = lambda x: x.mean() / x.std() * 252 ** .5
vol = A.rolling(63).std() * 252 ** .5
def stream(L):
    sig = np.sign(A.add(1).rolling(L).apply(np.prod, raw=True) - 1)
    w = (sig * .10 / vol / A.shape[1] * 3)
    w = w[w.index.weekday == 4].reindex(w.index).ffill().fillna(0)  # Friday rebalance
    return (w.shift() * ex).sum(1) - 5e-4 * w.diff().abs().sum(1) - .01 / 252 * w.clip(upper=0).abs().sum(1)
for L in (252, 126, 63):
    p = stream(L); ix = r.index.intersection(p.index); q = p[ix]
    print(f"L={L}: alone ex Sharpe all {sh(p):.2f}, 2017-19 {sh(p[:'2019']):.2f}, IS {sh(p['2020':'2023']):.2f}, OOS {sh(p['2024':]):.2f}; vol {p.std()*252**.5*100:.1f}%; corr to stack {r[ix].corr(q):.2f}")
    for k in (.5, 1, 2):
        y = r[ix] + k * q; e = y - f[ix]
        print(f"   stack + {k}x: ex Sharpe all {sh(e):.2f}, IS {sh(e[:'2023']):.2f}, OOS {sh(e['2024':]):.2f}; raw {sh(y):.2f}; maxDD {((1+y).cumprod()/(1+y).cumprod().cummax()-1).min()*100:.2f}%")
e = r - f[r.index]; print(f"stack: ex Sharpe all {sh(e):.2f}, IS {sh(e[:'2023']):.2f}, OOS {sh(e['2024':]):.2f}")
pd.DataFrame({L: stream(L) for L in (252, 126, 63)}).to_parquet('engine/.cache/etf_trend_streams.parquet')
