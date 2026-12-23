"""Advisor Perspectives "S&P Composite: Regression to Trend" chart (Nov 2026: real S&P 200% above its exponential trend,
record vs 1929 77%, 2000 101%). Goyal-Welch monthly file (combo_forecast.py reader: S&P index level, CRSP total return,
CPI inflation, T-bill). Real price = Index deflated by cumulated CPI. Deviation from a log-linear trend fitted (a) on the
full sample like the chart (look-ahead) and (b) in real time on data to date. Slope t of next 1/5/10-year real total
returns on the deviation; book in stocks when the real-time deviation is below its expanding median / below +50%, else
T-bills, vs buy-and-hold, by period.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/trend_deviation.py"""
import numpy as np
import pandas as pd
from engine.experiments.combo_forecast import g
from engine.experiments.output_gap import tstat

d = g[['Index', 'CRSP_SPvw', 'infl', 'Rfree']].copy()
d['cpi'] = (1 + d.infl.shift(1).fillna(0)).cumprod()   # CPI for month t is published in t+1 (combo_forecast lags infl too): deflate by what was known
lp = np.log(d.Index / d.cpi).dropna()
t = np.arange(len(lp))
full = pd.Series(lp.values - np.polyval(np.polyfit(t, lp.values, 1), t), lp.index)
rt = pd.Series({lp.index[i]: lp.iloc[i] - np.polyval(np.polyfit(t[:i + 1], lp.values[:i + 1], 1), i) for i in range(240, len(lp))})
print(f"data {lp.index[0]:%Y-%m}..{lp.index[-1]:%Y-%m}; latest deviation full-sample {np.expm1(full.iloc[-1]):+.0%}, real-time {np.expm1(rt.iloc[-1]):+.0%}")
real = (1 + d.CRSP_SPvw) / (1 + d.infl.shift(-1).fillna(0)) - 1   # shortcut: infl timing approx, monthly
PER = (('1890-1949', '1890', '1949'), ('1950-1989', '1950', '1989'), ('1990+', '1990', '2030'), ('all', '1890', '2030'))
print("slope t of next real total return on deviation (overlapping h-month windows: t scaled by 1/sqrt(h))  [" + ' | '.join(p for p, _, _ in PER) + "]")
for lab, s in (('full-sample trend', full), ('real-time trend', rt)):
    for h in (12, 60, 120):
        y = np.log1p(real).rolling(h).sum().shift(-h)
        z = pd.DataFrame({'x': s, 'y': y}).dropna()
        print(f"  {lab:18s} next {h // 12:2d}y " + ' | '.join(f"{tstat(z.x[a:b], z.y[a:b]) / h ** .5:+.1f}" if len(z[a:b]) > 24 else '  n/a' for _, a, b in PER))


def show(r, rf):
    eq = (1 + r).cumprod()
    e = r - rf
    return f"{(eq.iloc[-1] ** (12 / len(r)) - 1) * 100:+5.1f}% {e.mean() / e.std() * 12 ** .5:.2f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:+4.0f}"


r, rf = d.CRSP_SPvw.shift(-1), d.Rfree.shift(-1)
ok = r.notna() & rf.notna()
r, rf = r[ok], rf[ok]
print("books nominal CAGR / excess Sharpe / DD  [" + ' | '.join(p for p, _, _ in PER) + "]")
for lab, w in (('buy-and-hold', pd.Series(1.0, r.index)), ('deviation < expanding median', (rt < rt.expanding(120).median()).astype(float)),
               ('deviation < +50%', (np.expm1(rt) < 0.5).astype(float)), ('deviation < +100%', (np.expm1(rt) < 1.0).astype(float))):
    w = w.reindex(r.index).fillna(1.0)
    b = w * r + (1 - w) * rf
    print(f"  {lab:30s} in {w.mean():.0%} " + ' | '.join(show(b[a:c], rf[a:c]) for _, a, c in PER))
