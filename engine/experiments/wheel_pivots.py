"""Floor pivot points (P = (H+L+C)/3, R1 = 2P-L, S1 = 2P-H from the previous completed day / week / month, adjusted bars)
on QQQ: (1) put gates on the final wheel (earnings skip, exp_same, 1.0x): puts only above P, only below P, only on an S1
bounce (low <= S1 <= close); (2) call legs: final calls only below P, final calls OR a close above R1; (3) QQQ shares held
while the close is above P, else T-bills (signal at d's close, traded at d+1's close, 5 bp per side). 2020-03 on.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_pivots.py"""
import dataclasses
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
x, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
earn = ~pd.Series(earnings_block(bt.sessions), sess)
calls = rules(bt, 'QQQ')['down+intra']
hlc = pd.DataFrame({'h': b.adj_high, 'l': b.adj_low, 'c': x.adj})


def pivots(freq):
    """P, R1, S1 of the previous completed period, on each day of the current one."""
    if freq == 'D':
        p = hlc.shift(1)
    else:
        per = hlc.index.to_period(freq)
        g = hlc.groupby(per).agg({'h': 'max', 'l': 'min', 'c': 'last'}).shift(1)
        p = g.reindex(per).set_axis(hlc.index)
    P = (p.h + p.l + p.c) / 3
    return pd.DataFrame({'P': P, 'R1': 2 * P - p.l, 'S1': 2 * P - p.h})


f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
on = lambda s: s.reindex(sess).fillna(False).astype(bool)
run = lambda puts=earn, c=calls: wheel(bt, 'QQQ', c, True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP,
                                       puts=puts, lev=1.0)[0].reindex(sess).ffill().fillna(CAP)
print('[all | 2020-22 | 2023+] cagr / sharpe / max dd')
show = lambda name, e: print(f"  {name:36s} {f(e)} | {f(e[:'2022'])} | {f(e['2022-12-30':])}", flush=True)
show('final wheel 1.0x', run())
for k, fr in (('daily', 'D'), ('weekly', 'W-FRI'), ('monthly', 'M')):
    v = pivots(fr)
    above, s1 = on(x.adj > v.P), on((b.adj_low <= v.S1) & (x.adj >= v.S1))
    show(f'{k}: puts only above P', run(earn & above))
    show(f'{k}: puts only below P', run(earn & ~above))
    show(f'{k}: puts only on S1 bounce', run(earn & s1))
    show(f'{k}: calls only below P', run(c=calls & ~above))
    show(f'{k}: calls also above R1', run(c=calls | on(x.adj > v.R1)))

px = x.adj[x.adj.index >= '2019-01-01']
rf = (data.fred('DTB3') / 100 / 252).asof(px.index).shift(1).bfill()   # asof: FRED index is datetime64[us], bars are [ns]; lag 1: posts next day
ret = px.pct_change().fillna(0)
for k, fr in (('daily', 'D'), ('weekly', 'W-FRI'), ('monthly', 'M'), ('buy-hold', None)):
    w = pd.Series(1.0, px.index) if fr is None else (px > pivots(fr).P.reindex(px.index)).astype(float)
    w = w.shift(2).fillna(0)                                         # signal at d's close, traded at d+1's close
    r = w * ret + (1 - w) * rf - w.diff().abs().fillna(0) * 0.0005
    r = r.iloc[px.index.searchsorted('2020-03-02') - 1:].copy()   # base at the prior close: stats() drops the first level's return
    r.iloc[0] = 0
    show(f'QQQ shares {k}' + (' above P' if fr else ''), (1 + r).cumprod())
