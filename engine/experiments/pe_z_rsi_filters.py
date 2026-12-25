"""What to combine with the P/E z + RSI-over-30 swing (30 calendar days, pe_z_rsi_exits.py)? One fixed list of yes/no filters known at
the signal close. A filter counts only if yes beats no in both halves on z <= -2.5 AND on the wider z <= -2 pool. Returns minus SPY, 15 bp a side.
  python -I engine/experiments/pe_z_rsi_filters.py engine/.cache/pe_z engine/.cache/sse/SPY.json engine/.cache/sse/VIX.json"""
import contextlib, io, json, sys
import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()): exec(open('engine/experiments/pe_z_rsi_exits.py', encoding='utf-8').read())
q = json.load(open(sys.argv[3]))['chart']['result'][0]; vix = pd.Series(q['indicators']['quote'][0]['close'], pd.to_datetime(q['timestamp'], unit='s').normalize()).dropna(); vix = vix[~vix.index.duplicated(keep='last')].reindex(ix).ffill()
T, N, sec = pk['T'].reindex(columns=X.columns), pk['N'].reindex(columns=X.columns), pk['sec']; day = lambda m: m.reindex(ix, method='ffill')
pc = lambda k: X.pct_change(k, fill_method=None); g12 = day((T / T.shift(12) - 1).where((T > 0) & (T.shift(12) > 0))); g3 = day((N / N.shift(3) - 1).where((N > 0) & (N.shift(3) > 0)))
hi, lo = X.rolling(252, min_periods=120).max(), X.rolling(252, min_periods=120).min(); vol = r.rolling(60).std() * 252 ** .5; ss = lambda k: spy.rolling(k).mean()
srs = spy.pct_change(); su = srs.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); sd_ = (-srs.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean(); srsi = 100 * su / (su + sd_)
secm = pd.DataFrame({s: r[[c for c in X if sec[c] == s]].mean(axis=1) for s in sec.unique()}); sec63 = (1 + secm.fillna(0)).cumprod().pct_change(63); sp63 = spy.pct_change(63)
b_ = lambda s: np.repeat(s.values[:, None], X.shape[1], 1)
FL = {'SPY above its 200-day avg': b_(spy > ss(200)), 'SPY above its 50-day avg': b_(spy > ss(50)), 'SPY RSI under 45 (market weak too)': b_(srsi < 45), 'VIX over 20': b_(vix > 20), 'VIX over 25': b_(vix > 25), 'VIX below its level 5 sessions ago': b_(vix < vix.shift(5)),
      'stock above its 200-day avg': (X > s200_).values if (s200_ := X.rolling(200).mean()) is not None else None, 'stock down > 30% from 1y high': (X / hi - 1 < -.3).values, 'stock lagged SPY > 15 pts in 3m': (pc(63).sub(sp63, axis=0) < -.15).values, 'fresh 1y low in last 10 sessions': (X.rolling(10).min() <= lo).values,
      'one-year return positive': (pc(252) > 0).values, 'low volatility (60d < 35%)': (vol < .35).values, 'bounce day > +2%': (r > .02).values, 'fell > 10% in last 10 sessions': (pc(10) < -.10).values, 'EPS up over 12m': (g12 > 0).values, 'EPS up > 15% over 12m': (g12 > .15).values, 'typical-quarter EPS not falling (3m)': (g3 >= 0).values,
      'also cheap on one-off-proof P/E (<= -2)': (day(ZN) <= -2).values, 'its sector beat SPY in 3m': np.column_stack([(sec63[sec[c]] > sp63).values for c in X])}
base = K['RSI over 30']


def pool(lv):
    o = []
    for i, c in sorted(fire(entries(Z, lv), base)[0]):
        a = i + 1; e = cap[a]
        if ix[a] + pd.Timedelta(days=30) <= ix[-1]: o.append((ix[i], i, c, V[e, c] / V[a, c] - 1.003, V[e, c] / V[a, c] - 1.003 - (sp[e] / sp[a] - 1)))
    d = pd.DataFrame(o, columns=['d', 'i', 'c', 'r', 'x']); d['n10'] = [((d.i <= i) & (d.i > i - 10)).sum() for i in d.i]
    for k, f in FL.items(): d[k] = f[d.i, d.c]
    d['3+ signals in 10 sessions'] = d.n10 >= 3; return d


A_, B_ = pool(-2.5), pool(-2); print(f'base z <= -2.5 n{len(A_)} {A_.x.mean() * 100:+.1f}%; z <= -2 n{len(B_)} {B_.x.mean() * 100:+.1f}% win {(B_.r > 0).mean() * 100:.0f}%; between -2 and -2.5 only: see last line')
ks = list(FL) + ['3+ signals in 10 sessions']


def tt(d, y): m = d.d.dt.to_period('M').astype(str); e = np.where(y, (d.x - d.x[y].mean()) / y.sum(), -(d.x - d.x[~y].mean()) / (~y).sum()); return (d.x[y].mean() - d.x[~y].mean()) / (pd.Series(e, d.index).groupby(m).sum() ** 2).sum() ** .5


print(f'{"filter":42s} z<=-2.5: yes / no, gap t [gap to 2019|2020+]   ||  z<=-2: same  || pass')
G = {}
for k in ks:
    o = []; good = True
    for d in (A_, B_):
        y = d[k].astype(bool); h = d.d < '2020'; gp = [d.x[y & s].mean() - d.x[~y & s].mean() if min((y & s).sum(), (~y & s).sum()) >= 8 else np.nan for s in (h, ~h)]; good &= all(v > 0 for v in gp)
        o.append(f'{d.x[y].mean() * 100:+5.1f}% n{y.sum():3d} win {(d.r[y] > 0).mean() * 100:2.0f}% / {d.x[~y].mean() * 100:+5.1f}% n{(~y).sum():3d}  t{tt(d, y):+4.1f} [{gp[0] * 100:+5.1f}|{gp[1] * 100:+5.1f}]')
    bad = all(v < 0 for d in (A_, B_) for v in [d.x[d[k].astype(bool) & s].mean() - d.x[~d[k].astype(bool) & s].mean() for s in (d.d < '2020', d.d >= '2020')]); G[k] = good; print(f'{k:42s} {o[0]}  ||  {o[1]}  || {"HELPS" if good else "hurts" if bad else ""}')
rng = np.random.default_rng(5); mo = B_.d.dt.to_period('M').astype(str).values; um = np.unique(mo); rb = max(abs(tt(B_, B_[k].astype(bool))) for k in ks)   # permute which month's returns go with which filters: keep clusters
mx = []
for _ in range(400): p = rng.permutation(len(B_)); d = B_.copy(); d['x'] = B_.x.values[p]; mx.append(max(abs(tt(d, d[k].astype(bool))) for k in ks))
print(f'largest |t| of {len(ks)} filters on z <= -2: {rb:.1f}; by shuffling returns p = {np.mean(np.array(mx) >= rb):.3f}')
A_.to_pickle(f'{P}/swing_a.pkl'); B_.to_pickle(f'{P}/swing_b.pkl')
