"""RSI(14) of QQQ's rolling 14-day Sortino ratio (mean daily return / downside deviation over 14 sessions) and its
crossovers: of 50, up through 30 (oversold bounce), down through 70. (1) put gates on the final wheel (earnings skip, exp_same,
1.0x): puts only while RSI > 50 / < 50, only in the 5 sessions after an up-cross of 30; calls also on a down-cross of 70 / 50.
Also the raw Sortino crossing 0 and its own 14-day mean, and the RSI crossing its own 14-day mean, same gates. (2) QQQ shares held while RSI > 50, or from an up-cross of 30 until a down-cross of 70, else T-bills (signal at d's close,
traded at d+1's close, 5 bp per side), 2020-03 on and from the first bar.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_sortino14.py"""
import dataclasses
import pandas as pd
from engine import data
from engine.backtest import Backtest
from engine.config import Config
from engine.indicators import rsi
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
x, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
earn = ~pd.Series(earnings_block(bt.sessions), sess)
calls = rules(bt, 'QQQ')['down+intra']

f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
on = lambda s: s.reindex(sess).fillna(False).astype(bool)
run = lambda puts=earn, c=calls: wheel(bt, 'QQQ', c, True, 0.20, dte=7, exp_same=True, cd=0.5, cap=CAP,
                                       puts=puts, lev=1.0)[0].reindex(sess).ffill().fillna(CAP)
r = x.adj.pct_change()
so = r.rolling(14).mean() / r.clip(upper=0).pow(2).rolling(14).mean().pow(0.5) * 252 ** 0.5
so = so.replace([float('inf'), -float('inf')], float('nan')).ffill()   # no down day in 14 = infinite Sortino
sig, rs = so.rolling(14).mean(), rsi(so, 14)
up50 = rs > 50
cross = lambda m: m & ~m.shift(1, fill_value=False)
c30, d70, d50 = cross(rs > 30), cross(rs < 70), cross(~up50)
band = pd.Series(float('nan'), rs.index).mask(c30, 1).mask(d70, 0).ffill().fillna(0) > 0   # in from 30 up-cross to 70 down-cross
print(f'QQQ bars from {x.index[0]:%Y-%m-%d}'); print('[all | 2020-22 | 2023+] cagr / sharpe / max dd')
show = lambda name, e: print(f"  {name:40s} {f(e)} | {f(e[:'2022'])} | {f(e['2022-12-30':])}", flush=True)
show('final wheel 1.0x', run())
show('puts only RSI(Sortino) > 50', run(earn & on(up50)))
show('puts only RSI(Sortino) < 50', run(earn & on(~up50)))
show('puts only 5d after up-cross of 30', run(earn & on(c30.astype(int).rolling(5).max() > 0)))
show('puts only in 30-up to 70-down band', run(earn & on(band)))
show('calls also on down-cross of 70', run(c=calls | on(d70)))
show('calls also on down-cross of 50', run(c=calls | on(d50)))
for k, v, line in (('Sortino14 vs 0', so, 0), ('Sortino14 vs its 14d mean', so, sig), ('RSI(Sortino) vs its 14d mean', rs, rs.rolling(14).mean())):
    up = v > line
    show(f'{k}: puts only above', run(earn & on(up)))
    show(f'{k}: puts only below', run(earn & on(~up)))
    show(f'{k}: puts only 5d after up-cross', run(earn & on(cross(up).astype(int).rolling(5).max() > 0)))
    show(f'{k}: calls also on down-cross', run(c=calls | on(cross(~up))))

ret = x.adj.pct_change().fillna(0)
rf = (data.fred('DTB3') / 100 / 252).asof(ret.index).shift(1).fillna(0)   # FRED lag 1: posts next day
for a in ('2020-03-02', '2000-01-03'):
    for k, w in (('buy-hold', pd.Series(1.0, ret.index)), ('Sortino14 > 0', (so > 0).astype(float)),
                 ('Sortino14 > 14d mean', (so > sig).astype(float)), ('RSI(Sortino) > 50', up50.astype(float)),
                 ('RSI(Sortino) 30-up to 70-down', band.astype(float)),
                 ('RSI(Sortino) > its 14d mean', (rs > rs.rolling(14).mean()).astype(float))):
        w = w.shift(2).fillna(0)                                         # signal at d's close, traded at d+1's close
        v = (w * ret + (1 - w) * rf - w.diff().abs().fillna(0) * 0.0005)
        i = max(v.index.searchsorted(pd.Timestamp(a)) - 1, 0)   # from the close before the start: stats() measures from the first level
        show(f'QQQ shares from {a[:4]} {k}', (1 + v).cumprod().iloc[i:])
