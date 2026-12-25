"""Follow-ups on the two leads of ideas 61-100, 2026-12-25: 84 eggs -> CALM and 87 ETH/BTC rotation while BTC trends.
Controls: the plain trend-filtered BTC sleeve, lookback / threshold grids, per-episode CALM returns, best episode removed."""
import sys, os; sys.path.insert(0, 'engine/experiments/ideas100')
from h import *
def msl(nm, r, on, w):
    on = lag(on.astype(float)).fillna(0)
    return row(f'{nm} w{w:g}', RS + w * on * (r.reindex(IDX).fillna(0) - TB - .015 / 252))
def mon(s):
    s = s.copy(); s.index = s.index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=45); return s
head('87 ETH/BTC rotation while BTC trends: controls and grid'); base()
bt = pd.read_parquet(C + 'crypto/kl_spot_BTCUSDT.parquet').c; et = pd.read_parquet(C + 'crypto/kl_spot_ETHUSDT.parquet').c
bt.index, et.index = pd.to_datetime(bt.index), pd.to_datetime(et.index)
br, er_ = bt.reindex(IDX, method='ffill').pct_change(), et.reindex(IDX, method='ffill').pct_change()
f = lambda s: s.reindex(IDX, method='ffill')
for ma in (50, 100, 200):
    up = f(bt > bt.rolling(ma).mean()); OUT.append(f'  BTC > {ma}d on {up.mean()*100:.0f}% of sessions')
    msl(f'BTC while BTC > {ma}d', br, up, .1); msl(f'ETH while ETH > {ma}d', er_, f(et > et.rolling(ma).mean()), .1)
    msl(f'50/50 while BTC > {ma}d', (br + er_) / 2, up, .1)
    for lb in (14, 30, 60):
        rr = er_.where(lag(f(et / bt).pct_change(lb) > 0).fillna(0).astype(bool), br)
        msl(f'rotation {lb}d while BTC > {ma}d', rr, up, .1)
up = f(bt > bt.rolling(100).mean()); rr = er_.where(lag(f(et / bt).pct_change(30) > 0).fillna(0).astype(bool), br)
for w in (.05, .15): msl('rotation 30d while BTC > 100d', rr, up, w); msl('BTC while BTC > 100d', br, up, w)
x = RS + .1 * lag(up.astype(float)).fillna(0) * (rr.reindex(IDX).fillna(0) - TB - .015 / 252)
OUT.append('  by year (stack vs rotation 30d while BTC > 100d w0.1): ' + '  '.join(
    f"{y}: {((1+RS[str(y)]).prod()-1)*100:.0f}/{((1+x[str(y)]).prod()-1)*100:.0f}" for y in range(2020, 2027)))

head('84 eggs -> CALM: thresholds, episodes'); base()
e = fred('APU0000708111'); r = px('CALM').pct_change()
for th in (.1, .2, .3, .4):
    on = mon((e.pct_change(3) > th).astype(float)).reindex(IDX, method='ffill').fillna(0).astype(bool); msl(f'eggs 3m > +{th:.0%} -> CALM', r, on, .25)
on = mon((e.pct_change(3) > .2).astype(float)).reindex(IDX, method='ffill').fillna(0)
o = lag(on).fillna(0); ep = (o.diff() == 1).cumsum().where(o > 0)
g = r.reindex(IDX).fillna(0)[ep.notna()].groupby(ep.dropna())
eps = pd.DataFrame({'start': g.apply(lambda x: x.index[0].date()), 'days': g.size(), 'CALM': g.apply(lambda x: (1 + x).prod() - 1)})
OUT += ['  ' + l for l in eps.to_string().split('\n')]
best = eps.CALM.idxmax(); keep = ep.ne(best) & ep.notna()
row('eggs > +20% -> CALM w0.25, best episode removed', RS + .25 * keep.astype(float) * (r.reindex(IDX).fillna(0) - TB - .015 / 252))
OUT.append(f'  CALM report: entry when egg CPI average price 3m change > 20%, used 45 days after the month')
save('ideas100_61_100b', 'Ideas 61-100 follow-ups: ETH/BTC rotation while BTC trends; eggs -> CALM', 'VERDICT')
