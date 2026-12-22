"""Delta of the put sold at the week's last close (most puts: 7-DTE expires Friday, re-sold that close) by the week's
move or its weekly candle at 16:00 (week open .. Friday close, adjusted). Other weeks / days keep 0.20.
IS <= 2023, OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_friday_delta.py"""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
x, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **k: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | k))[0].reindex(sess))

d = pd.DataFrame({'o': b.adj_open, 'h': b.adj_high, 'l': b.adj_low, 'c': x.adj}).reindex(sess)
wk = d.index.to_period('W-FRI')
last = pd.Series(d.index, d.index).groupby(wk).transform('max') == d.index          # week's last session
g = d.groupby(wk)
W = pd.DataFrame({'o': g.o.transform('first'), 'h': g.h.cummax(), 'l': g.l.cummin(), 'c': d.c})   # week so far
prev = d.c.shift(1)[g.c.cumcount() == 0].reindex(d.index).groupby(wk).transform('first')   # last week's close
ret = W.c / prev - 1
body, rng = (W.c - W.o).abs(), (W.h - W.l).replace(0, float('nan'))
up, lo = W.h - W[['o', 'c']].max(axis=1), W[['o', 'c']].min(axis=1) - W.l
B = {'week < -3%': ret < -.03, 'week -3..-1%': (ret >= -.03) & (ret < -.01), 'week -1..+1%': ret.abs() <= .01,
     'week +1..+3%': (ret > .01) & (ret <= .03), 'week > +3%': ret > .03,
     'candle green': W.c > W.o, 'candle red': W.c < W.o, 'doji (body < 10% range)': body < .1 * rng,
     'hammer (low wick >= 2x body)': (lo >= 2 * body) & (up < body), 'shooting star (up wick >= 2x body)': (up >= 2 * body) & (lo < body),
     'marubozu green (body >= 80%)': (body >= .8 * rng) & (W.c > W.o), 'marubozu red (body >= 80%)': (body >= .8 * rng) & (W.c < W.o)}
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd; delta changed only at the week\'s last close of that bucket')
print(f"  {'final (0.20)':46s} {run()}")
for k, m in B.items():
    m = (m & last).fillna(False)
    print(f"  {k} ({m.sum()} weeks)")
    for dl in (0.10, 0.15, 0.25, 0.30):
        print(f"    {f'delta {dl:.2f}':44s} {run(pd_=pd.Series(0.20, sess).mask(m, dl))}")
