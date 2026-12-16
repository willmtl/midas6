"""Distance-method pairs trading (Gatev, Goetzmann & Rouwenhorst 2006, RFS) on the top 500 stocks by dollar volume
(volume_batch.py universe, point-in-time each January). Every 6 months: formation = the prior 252 days of normalised
total-return prices, the 20 pairs with the smallest sum of squared differences. Trading = the next 126 days: open when
the spread (renormalised at the start of trading) moves more than 2 formation sd, long the loser and short the winner,
close when the spread crosses zero, a leg's data ends, or the period ends. $1 per pair committed, 10 bp a side per leg.
Volume twist (Engelberg, Gao & Jagannathan 2009: news-driven divergences do not converge; volume as the news proxy):
each trade is tagged with both legs' volume over the 5 days before opening, relative to their own 60-day mean.
Book CAGR / Sharpe [all | <=2021 | 2022+], trade return by divergence-volume tercile.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/pairs_ggr.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP, COST, NP, FORM, TRADE = 500, 1e-3, 20, 252, 126


def members(year):   # same as volume_batch.py
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:TOP]]


cols = {}
for y in range(2017, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-01-01']
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close), ('v', b.volume * b.close / b.adj_close)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
vrel = (P['v'] / P['v'].rolling(60).mean().shift()).reindex(c.index)
R = c.pct_change(fill_method=None).shift(-1).values   # R[t] = close t -> close t+1, position set at close t
C, V = c.values, vrel.values
print('loaded', c.shape[1], 'tickers', c.index[0].date(), '..', c.index[-1].date())

pnl = pd.Series(0.0, c.index)
trades = []
for s in range(FORM + 252, len(c) - 1, TRADE):   # first formation from 2017 membership
    F = C[s - FORM:s]
    ok = np.where(~np.isnan(F).any(0) & live.values[s - 1])[0]
    ok = ok[np.diff(np.log(F[:, ok]), axis=0).std(0) > .01]   # stocks only: drops cash / bond / index ETFs (GGR use CRSP common stock)
    N = F[:, ok] / F[0, ok]
    sq = (N ** 2).sum(0)
    D = sq[:, None] + sq[None, :] - 2 * N.T @ N
    D[np.tril_indices(len(ok))] = np.inf
    rc = np.corrcoef(np.diff(np.log(F[:, ok]), axis=0).T)
    pick = [f for f in np.argsort(D, axis=None)[:5000] if rc[np.unravel_index(f, D.shape)] < .95][:NP]   # drop share-class twins
    for flat in pick:
        i, j = ok[np.array(np.unravel_index(flat, D.shape))]
        sd = (C[s - FORM:s, i] / C[s - FORM, i] - C[s - FORM:s, j] / C[s - FORM, j]).std()
        p, t0 = 0, None
        for t in range(s, min(s + TRADE, len(c) - 1)):
            sp = C[t, i] / C[s - 1, i] - C[t, j] / C[s - 1, j]
            dead = np.isnan(sp) or np.isnan(R[t, i]) or np.isnan(R[t, j]) or t == min(s + TRADE, len(c) - 1) - 1
            new = p
            if p == 0 and not dead and abs(sp) > 2 * sd:
                new, t0 = -np.sign(sp), t
                tag = np.nanmean([V[t - 4:t + 1, i], V[t - 4:t + 1, j]])
            elif p != 0 and (dead or np.sign(sp) == p):   # closed: spread crossed zero
                new = 0
            cost = COST * 2 * abs(new - p) / 2
            day = new * (R[t, i] - R[t, j]) / 2 if new and not dead else 0
            pnl.iloc[t] += (day - cost) / NP
            if p != 0 and new == 0:
                trades.append(dict(d=c.index[t0], ret=pnl_tr - cost, gross=pnl_tr + 2 * cost, vol=tag, sd=sd))
            pnl_tr = (pnl_tr if p else 0) + day - (cost if new and not p else 0)
            p = new
pnl = pnl[c.index[FORM + 252]:]


def show(x):
    def one(s):
        return f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


print(f"book {pnl.index[0].date()}..  [all | <=2021 | 2022+]\n  {show(pnl)}")
T = pd.DataFrame(trades).set_index('d').sort_index()
print(f"trades {len(T)}, mean {T.ret.mean() * 100:+.2f}% hit {(T.ret > 0).mean():.0%} | <=2021 {T.ret[:'2021'].mean() * 100:+.2f}% "
      f"| 2022+ {T.ret['2022':].mean() * 100:+.2f}%")
print(f"  gross mean {T.gross.mean() * 100:+.2f}% hit {(T.gross > 0).mean():.0%}, median formation sd {T.sd.median():.3f}")
q = T.vol.rank(pct=True)
for lab, m in (('divergence on low volume', q < 1 / 3), ('mid', (q >= 1 / 3) & (q < 2 / 3)), ('divergence on high volume', q >= 2 / 3)):
    x = T.ret[m]
    print(f"  {lab:26s} n {len(x):4d} mean {x.mean() * 100:+.2f}% t {x.mean() / x.std() * len(x) ** .5:+.1f} hit {(x > 0).mean():.0%}"
          f" | <=2021 {x[:'2021'].mean() * 100:+.2f}% | 2022+ {x['2022':].mean() * 100:+.2f}%  (vol x{x.index.size and T.vol[m].median():.2f})")
