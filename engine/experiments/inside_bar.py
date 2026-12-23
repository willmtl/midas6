"""Inside-bar breakout on large caps (video 3pXwDPbIie8, StrategyQuant on S&P 500 stocks: ~10%/yr, DD 24%, then a market
filter). Polygon grouped days 2017+ (unadjusted; a ticker is void 252 sessions after a +-60% day). Universe: top 500 by
prior 20-session dollar volume, close >= $5. Inside bar t: H_t < H_t-1 and L_t > L_t-1. Buy stop at the mother high on
t+1 only (fill max(open, mother high)); stop at the mother low (fill min(open, stop); same-day stop-out assumed when the
entry day's low breaks it); from t+2 exit at the close below the lowest low of the prior 5 bars; 60-session cap. Trade
return minus the equal-weight universe over the same closes (entry day: from the prior close). Splits: compression score
(mother range / inside range) top quintile, SPY > 200-day SMA, halves. No costs."""
import glob
import numpy as np
import pandas as pd
from engine import data

fs = sorted(glob.glob('engine/.cache/grouped/*.parquet'))
D = {k: {} for k in 'ohlcv'}
for f in fs:
    g = pd.read_parquet(f)
    g = g[g.ticker.str.fullmatch(r'[A-Z]{1,5}') & (g.close >= 5)]
    if len(g) < 2000:
        continue
    g = g.drop_duplicates('ticker').set_index('ticker')
    d = pd.Timestamp(f[-18:-8])
    for k, c in zip('ohlcv', ('open', 'high', 'low', 'close', 'volume')):
        D[k][d] = g[c]
dv = pd.DataFrame(D['c']).T.sort_index() * pd.DataFrame(D['v']).T.sort_index()
top = dv.rolling(20, min_periods=15).mean().shift().rank(axis=1, ascending=False) <= 500
cols = top.columns[top.any()]
O, H, L, C = (pd.DataFrame(D[k]).T.sort_index().reindex(columns=cols) for k in 'ohlc')
top = top[cols]
r = C / C.shift() - 1
void = (r.abs() > 0.6).astype(float).rolling(252, min_periods=1).max() > 0
mk = r.where(top.shift() & ~void).mean(1).fillna(0)          # equal-weight universe daily return
mcum = (1 + mk).cumprod().values
spy = data.bars('SPY', '2016-01-01')['adj_close'].reindex(C.index)
bull = (spy > spy.rolling(200).mean()).values
idx = C.index
rows = []
o, h, l, c, tp, vd = O.values, H.values, L.values, C.values, top.values, void.values
n = len(idx)
for j in range(len(cols)):
    oj, hj, lj, cj = o[:, j], h[:, j], l[:, j], c[:, j]
    ins = np.flatnonzero((hj[1:] < hj[:-1]) & (lj[1:] > lj[:-1])) + 1
    for t in ins:
        e = t + 1
        if e >= n - 1 or not tp[t, j] or vd[e, j] or np.isnan(hj[e]) or hj[e] <= hj[t - 1]:
            continue
        mh, ml = hj[t - 1], lj[t - 1]
        px = max(oj[e], mh)
        if lj[e] <= ml:
            x, xd = ml, e
        else:
            x, xd = None, None
            for k in range(e + 1, min(e + 60, n)):
                if np.isnan(cj[k]) or vd[k, j]:
                    x, xd = cj[k - 1], k - 1; break
                if lj[k] <= ml:
                    x, xd = min(oj[k], ml), k; break
                if cj[k] < np.nanmin(lj[k - 5:k]):
                    x, xd = cj[k], k; break
            if x is None:
                xd = min(e + 59, n - 1); x = cj[xd]
        ret = x / px - 1
        rows.append((idx[t], cols[j], ret, ret - (mcum[xd] / mcum[e - 1] - 1), xd - e + 1,
                     (mh - ml) / max(hj[t] - lj[t], 1e-9), bull[t]))
T = pd.DataFrame(rows, columns=['d', 'tk', 'ret', 'xs', 'hold', 'score', 'bull'])
T['q5'] = T.groupby('d').score.rank(pct=True) > 0.8


def row(x):
    x = x.sort_values()
    k = max(1, len(x) // 100)
    return (f"n {len(x):6d} win {(x > 0).mean()*100:4.1f}% mean {x.mean()*100:+6.2f}% median {x.median()*100:+6.2f}% "
            f"mean-top1% {x.iloc[:-k].mean()*100:+6.2f}% t {x.mean() / x.std() * np.sqrt(len(x)):+5.1f}")


out = [__doc__.split('\n')[0], f"{len(T)} trades {T.d.min():%Y-%m}..{T.d.max():%Y-%m}, mean hold {T.hold.mean():.1f} sessions; "
       "rows: raw trade return | excess vs equal-weight universe"]
for nm, s in (('all', T), ('SPY > SMA200', T[T.bull]), ('SPY < SMA200', T[~T.bull]), ('top-quintile compression', T[T.q5]),
              ('2017-21', T[T.d.dt.year <= 2021]), ('2022+', T[T.d.dt.year >= 2022]),
              ('bull 2017-21', T[T.bull & (T.d.dt.year <= 2021)]), ('bull 2022+', T[T.bull & (T.d.dt.year >= 2022)])):
    out += [nm, '  raw ' + row(s['ret']), '  xs  ' + row(s['xs'])]
txt = '\n'.join(out)
print(txt)
open('engine/reports/inside_bar.txt', 'w').write(txt + '\n')
