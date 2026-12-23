# MOVE jumps, TLT options lag (list 8 #10). TLT 30d implied vol = Cboe VXTLT; rate vol = ICE MOVE (Yahoo ^MOVE).
# Fit (past 250 sessions only): log VXTLT ~ a + b log MOVE + c log(10y yield) (TLT's price vol ~ duration x bp vol, and
# duration falls as yields rise). Signal: MOVE up >= 10% on the day while VXTLT's residual drops to z <= -1.5 (TLT options
# barely repriced). Then (1) does the residual close (VXTLT catches up) over 1/5 sessions vs all days, and (2) does buying
# TLT vol pay: forward 21-session realized vol of TLT (close to close) minus VXTLT at the signal, vs all days. A long
# straddle delta-hedged daily earns about (RV^2 - IV^2) T / (2 IV) per unit vega-normalized; positive RV - IV is needed
# before any spread. Options priced only if (1) or (2) holds IS 2011-23 and OOS 2024+.
# Output: engine/reports/move_tlt_iv_lag.txt
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments._list8 import yahoo, vxtlt
tlt = D.bars('TLT', start='2010-01-01').adj_close
df = pd.DataFrame({'mv': yahoo('move'), 'vx': vxtlt(), 'y': yahoo('tnx')}).reindex(tlt.index).dropna()
df = df[df.index >= '2010-01-01']
L = np.log(df)
B = pd.DataFrame(index=df.index, columns=['a', 'b', 'c'], dtype=float)
for i in range(250, len(L)):
    w = L.iloc[i - 250:i]
    B.iloc[i] = np.linalg.lstsq(np.c_[np.ones(250), w.mv, w.y], w.vx.to_numpy(), rcond=None)[0]
res = L.vx - (B.a + B.b * L.mv + B.c * L.y)
z = (res - res.rolling(250).mean().shift()) / res.rolling(250).std().shift()
mvj = df.mv.pct_change()
lr = np.log(tlt).diff().reindex(df.index)
rv = lr[::-1].rolling(21).std()[::-1].shift(-1) * np.sqrt(252) * 100   # sessions t+1..t+21
gap = rv - df.vx
dz = {h: res.shift(-h) - res for h in (1, 5)}
def thin(mask, g=10):
    out, last = [], -999
    for i, m in enumerate(mask.to_numpy()):
        if m and i - last >= g: out.append(mask.index[i]); last = i
    return pd.DatetimeIndex(out)
ok = B.b.notna() & z.notna()
groups = {'MOVE +10%, VXTLT lags (z<=-1.5)': thin(ok & (mvj >= .10) & (z <= -1.5)),
          'MOVE +10%, VXTLT kept up (z>-0.5)': thin(ok & (mvj >= .10) & (z > -0.5)),
          'any MOVE +10% day': thin(ok & (mvj >= .10)),
          'VXTLT lags (z<=-1.5), no MOVE jump': thin(ok & (mvj < .03) & (z <= -1.5)),
          'all days': df.index[ok]}
out = [f'MOVE, VXTLT, ^TNX daily {df.index[0].date()}..{df.index[-1].date()}; fit 250 sessions; avg MOVE elasticity {B.b.mean():+.2f}',
       'resid change in log points x100 (positive = VXTLT catches up); RV-IV in vol points (21 sessions forward, close to close)']
for nm, idx in groups.items():
    idx = idx[idx.isin(gap.dropna().index)]
    g, d1, d5 = gap[idx], dz[1][idx] * 100, dz[5][idx] * 100
    i, o = g[g.index < '2024'], g[g.index >= '2024']
    out.append(f'{nm:36s} n{len(g):4d} | dres h1 med {d1.median():+.2f} h5 med {d5.median():+.2f} | RV-IV med {g.median():+.2f} '
               f'mean {g.mean():+.2f} win {(g > 0).mean():.0%} | IS n{len(i)} med {i.median():+.2f} OOS n{len(o)} med {o.median():+.2f} | '
               f'best {g.max():+.1f} med ex-best {g.drop(g.idxmax()).median() if len(g) > 1 else np.nan:+.2f}')
sig = groups['MOVE +10%, VXTLT lags (z<=-1.5)']
out.append('\nsignal dates (MOVE jump %, z, RV-IV): ' + ' '.join(f'{d.date()}({mvj[d] * 100:+.0f}%,{z[d]:+.1f},{gap.get(d, np.nan):+.1f})' for d in sig))
print('\n'.join(out)); open('engine/reports/move_tlt_iv_lag.txt', 'w').write('\n'.join(out) + '\n')
