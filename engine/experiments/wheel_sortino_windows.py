"""Follow-up to wheel_sortino14: the RSI(14) of the 14-day Sortino never falls below 32.7, so test reachable levels
(puts only from an up-cross of 40 until a down-cross of 60, and 35/65), and Sortino windows 7 / 21 / 42 / 63 vs 0
(puts only below 0 / only above, calls also on a down-cross), on the final wheel 2020-03 on.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_sortino_windows.py"""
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
sortino = lambda n: (r.rolling(n).mean() / r.clip(upper=0).pow(2).rolling(n).mean().pow(0.5)).replace(
    [float('inf'), -float('inf')], float('nan')).ffill()
cross = lambda m: m & ~m.shift(1, fill_value=False)
print('[all | 2020-22 | 2023+] cagr / sharpe / max dd')
show = lambda name, e: print(f"  {name:44s} {f(e)} | {f(e[:'2022'])} | {f(e['2022-12-30':])}", flush=True)   # 2023+ from the 2022 year-end close
show('final wheel 1.0x', run())
rs = rsi(sortino(14), 14)
for lo, hi in ((40, 60), (35, 65)):
    band = pd.Series(float('nan'), rs.index).mask(cross(rs > lo), 1).mask(cross(rs < hi), 0).ffill().fillna(0) > 0
    show(f'RSI(Sortino14) {lo}-up to {hi}-down: puts only in', run(earn & on(band)))
    show(f'RSI(Sortino14) {lo}-up to {hi}-down: puts only out', run(earn & on(~band)))
    show(f'RSI(Sortino14) calls also on down-cross of {hi}', run(c=calls | on(cross(rs < hi))))
for n in (7, 21, 42, 63):
    up = sortino(n) > 0
    show(f'Sortino{n} < 0: puts only', run(earn & on(~up)))
    show(f'Sortino{n} > 0: puts only', run(earn & on(up)))
    show(f'Sortino{n}: calls also on down-cross of 0', run(c=calls | on(cross(~up))))
