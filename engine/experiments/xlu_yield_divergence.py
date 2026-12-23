# XLU holds up while yields rise (list 8 #4): rolling 250-session OLS of XLU daily return on SPY return and the change
# in the 10y yield (past only). Signal: 10y up >= 15 bp over 5 sessions and XLU's 5-session residual (actual - fitted)
# z >= +1.5 (utilities hold up much better than the yield move predicts); one signal per 20 sessions. Forward XLU
# 10/20-session return from the signal close vs all days, vs the same 5d yield rise without divergence, and vs a utility
# momentum rule (XLU 20d return > 0, held 20d). Underlying first: options only if it holds IS 2011-23 and OOS 2024+.
# Output: engine/reports/xlu_yield_divergence.txt
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments._list8 import yahoo
px = pd.DataFrame({t: D.bars(t, start='2010-01-01').adj_close for t in ('XLU', 'SPY')}).dropna()
y = yahoo('tnx').reindex(px.index).ffill()
r = px.pct_change(); dy = y.diff() * 100   # bp
X = pd.concat([r.SPY, dy], axis=1, keys=['m', 'y']).dropna(); ry = r.XLU.reindex(X.index)
beta = pd.DataFrame(index=X.index, columns=['a', 'm', 'y'], dtype=float)
for i in range(250, len(X)):
    A = np.c_[np.ones(250), X.iloc[i - 250:i].to_numpy()]
    beta.iloc[i] = np.linalg.lstsq(A, ry.iloc[i - 250:i].to_numpy(), rcond=None)[0]
B = beta.shift(0)   # fitted on sessions before i only (window ends at i-1)
res = ry - (B.a + B.m * X.m + B.y * X.y)
res5 = res.rolling(5).sum(); z = (res5 - res5.rolling(250).mean().shift(5)) / res5.rolling(250).std().shift(5)
dy5 = y.diff(5).reindex(X.index) * 100
c = px.XLU.reindex(X.index)
fw = {h: c.shift(-h) / c - 1 for h in (10, 20)}
def thin(mask, gap=20):
    out, last = [], -999
    for i, m in enumerate(mask.to_numpy()):
        if m and i - last >= gap: out.append(mask.index[i]); last = i
    return pd.DatetimeIndex(out)
sig = thin((dy5 >= 15) & (z >= 1.5) & B.y.notna())
rise = thin((dy5 >= 15) & (z.abs() < 0.5) & B.y.notna())
mom = thin((c / c.shift(20) - 1 > 0) & B.y.notna())
alld = X.index[B.y.notna() & fw[20].notna()]
out = [f'XLU, SPY adjusted closes, 10y (^TNX); fit 250 sessions; avg yield beta {B.y.mean() * 1e4:+.2f} bp XLU per bp 10y',
       'forward XLU return in %, IS 2011-23 / OOS 2024+; top = largest single event']
def show(name, idx):
    for h in (10, 20):
        v = fw[h].reindex(idx).dropna() * 100
        if not len(v): out.append(f'{name:28s} h{h} n0'); continue
        i, o = v[v.index < '2024'], v[v.index >= '2024']
        t = v.mean() / v.std() * np.sqrt(len(v)) if len(v) > 2 else np.nan
        out.append(f'{name:28s} h{h:2d} n{len(v):3d} mean {v.mean():+.2f} med {v.median():+.2f} t {t:+.2f} win {(v > 0).mean():.0%} '
                   f'| IS n{len(i)} med {i.median():+.2f} sum {i.sum():+.1f} | OOS n{len(o)} med {o.median():+.2f} sum {o.sum():+.1f} '
                   f'| best {v.max():+.1f} sum ex-best {v.sum() - v.max():+.1f}')
show('signal: yields up, XLU holds', sig); show('yields up, XLU as fitted', rise); show('momentum 20d>0', mom); show('all days', alld)
out.append('\nsignal dates: ' + ' '.join(f'{d:%Y-%m-%d}({fw[20].get(d, np.nan) * 100:+.1f})' for d in sig))
print('\n'.join(out)); open('engine/reports/xlu_yield_divergence.txt', 'w').write('\n'.join(out) + '\n')
