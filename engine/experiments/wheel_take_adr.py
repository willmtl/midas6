"""(1) Take profit on the live wheel's put, then re-sell at once at another delta (fixed point: the take days get that delta,
3 passes). (2) Average Day Range (ADR20 = 20d mean of (high - low) / close) on the wheel: put delta by ADR regime, skip puts
after a range-expansion day, take profit only in high ADR. (3) ADR standalone on index/sector ETFs 2004+: squeeze breakout,
range-expansion bounce, calm-regime timing; 5d forward excess over the unconditional 5d mean, IS <= 2014, OOS 2015+."""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.wheel import wheel, rules, stats, earnings_block
from engine.experiments.wheel_overlay_mtm import bt, sess, E0, edge, fs, IS, OOS

earn = ~pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, dte=7, exp_same=True, cd=0.5, cap=208_627, puts=earn)
run = lambda pd_=0.20, **kw: wheel(bt, 'QQQ', pd_=pd_, **(base | kw))
row = lambda name, e: print(f"{name:42s} {fs(e)} edge {edge(e, 'all'):+6.2f} IS {edge(e[IS], 'is'):+6.2f} OOS {edge(e[OOS], 'oos'):+6.2f}", flush=True)
e0 = run()[0].reindex(sess).ffill().dropna()
row('live wheel', e0)

print('(1) take profit on puts, then re-sell at delta X')
for take in (0.5, 0.25, 0.1):
    for X in (0.10, 0.15, 0.20, 0.25, 0.30):
        p = pd.Series(0.20, sess)
        for _ in range(3):
            e, log = run(p, take=take, take_rights='P')
            took = pd.DatetimeIndex([l[0] for l in log if l[1] == 'took'])
            p = pd.Series(0.20, sess); p[took] = X
        row(f"take {take:.0%} left, re-sell {X:.2f} ({len(took)} takes)", e.reindex(sess).ffill().dropna())

b = bt.t['QQQ'].bars.reindex(sess)
rng = (b.adj_high - b.adj_low) / b.adj_close
adr = rng.rolling(20).mean()
hi = (adr > adr.rolling(252, min_periods=60).median()).shift(1, fill_value=False)   # prior close: the put is sold at d's close
print(f"(2) ADR on the wheel: QQQ ADR20 mean {adr.mean():.2%}, high-ADR share {hi.mean():.0%}")
for lo_d, hi_d in ((0.20, 0.10), (0.20, 0.15), (0.20, 0.30), (0.25, 0.15), (0.30, 0.20), (0.15, 0.25)):
    row(f"put delta low ADR {lo_d:.2f} / high {hi_d:.2f}", run(pd.Series(np.where(hi, hi_d, lo_d), sess))[0].reindex(sess).ffill().dropna())
for k in (1.5, 2.0, 2.5):
    gate = earn & ~(rng > k * adr.shift(1)).shift(1, fill_value=False)
    row(f"skip put after range > {k} x ADR20 ({(~gate & earn).sum()} days)", run(puts=gate)[0].reindex(sess).ffill().dropna())
for k in (1.0, 1.5):
    gate = earn & (rng <= k * adr.shift(1)).shift(1, fill_value=False)
    row(f"put only after range <= {k} x ADR20 days", run(puts=gate)[0].reindex(sess).ffill().dropna())

print('(3) ADR standalone, 5d forward return minus unconditional 5d mean, per signal and ETF')
ETF = ('SPY', 'QQQ', 'IWM', 'DIA', 'XLK', 'XLF', 'XLE', 'XLV', 'XLI', 'XLY', 'XLP', 'XLU', 'XLB', 'GLD', 'TLT', 'EEM')
R = []
for tk in ETF:
    try:
        d = data.bars(tk, '2003-01-01')
    except Exception as ex:
        print(tk, 'no data', ex); continue
    c, h, l = d.adj_close, d.adj_high, d.adj_low
    r = (h - l) / c; a20, a5 = r.rolling(20).mean(), r.rolling(5).mean()
    f5 = c.shift(-5) / c - 1; x5 = f5 - f5.mean()
    sig = {'squeeze: ADR5/ADR20 < 0.6, close > prior high': (a5 / a20 < 0.6) & (c > h.shift(1)),
           'squeeze: ADR5/ADR20 < 0.6, close < prior low': (a5 / a20 < 0.6) & (c < l.shift(1)),
           'expansion: range > 2 x ADR20, down day': (r > 2 * a20.shift(1)) & (c < c.shift(1)),
           'expansion: range > 2 x ADR20, up day': (r > 2 * a20.shift(1)) & (c > c.shift(1)),
           'close in top 10% of range, range > ADR20': (r > a20.shift(1)) & ((c - l) / (h - l) > 0.9),
           'close in bottom 10% of range, range > ADR20': (r > a20.shift(1)) & ((c - l) / (h - l) < 0.1)}
    for name, s in sig.items():
        for per, m in (('IS', x5.index <= '2014-12-31'), ('OOS', x5.index > '2014-12-31')):
            v = x5[s & m].dropna()
            keep, last = [], -5
            for j, p in enumerate(c.index.get_indexer(v.index)):   # non-overlapping 5d windows: clustered signal days inflate t
                if p - last >= 5:
                    keep.append(j); last = p
            v = v.iloc[keep]
            R.append(dict(sig=name, tk=tk, per=per, n=len(v), mean=v.mean(), t=v.mean() / v.std() * np.sqrt(len(v)) if len(v) > 2 else np.nan))
    calm = (a20 < a20.rolling(252, min_periods=60).median()).shift(1, fill_value=False)
    dr = c.pct_change().fillna(0)
    for nm, v in (('B&H', dr), ('calm ADR only', dr.where(calm, 0))):
        s = stats((1 + v[v.index > '2014-12-31']).cumprod())
        R.append(dict(sig=f'timing {nm} (OOS Sharpe)', tk=tk, per='OOS', n=int(calm.sum()), mean=s['sharpe'], t=s['max_dd']))
R = pd.DataFrame(R)
ev = R[~R.sig.str.startswith('timing')]
print((ev.groupby(['sig', 'per']).apply(lambda z: pd.Series(dict(etfs=len(z), n=z.n.sum(), mean_pct=(z['mean'] * z.n).sum() / z.n.sum() * 100,
       pos=(z['mean'] > 0).mean(), t_gt2=(z.t > 2).sum(), t_lt_m2=(z.t < -2).sum())))).round(3).to_string())
tm = R[R.sig.str.startswith('timing')].pivot(index='tk', columns='sig', values='mean')
print('OOS 2015+ Sharpe, B&H vs hold only when ADR20 below its 1y median:'); print(tm.round(2).to_string())
