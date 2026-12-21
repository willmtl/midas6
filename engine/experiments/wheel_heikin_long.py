"""Heikin-Ashi on longer candles in the final wheel: monthly candles (completed month, known at its last close), and
the current week's / month's unfinished candle (open, high and low so far and today's close, against the HA open set by
the completed candles, so it is known at today's close). IS <= 2023, OOS 2024+. Weekly completed candles:
wheel_heikin_weekly.py."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.indicators import ema
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
x, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
k = x.adj / b.close                                                  # adjustment factor for O/H/L
d = pd.DataFrame({'o': b.open * k, 'h': b.high * k, 'l': b.low * k, 'c': x.adj})


def ha(freq):
    """(red of the last completed candle, red of the unfinished candle so far), both per day."""
    p = d.index.to_period(freq)
    g = d.groupby(p)
    w = pd.DataFrame({'o': g.o.first(), 'h': g.h.max(), 'l': g.l.min(), 'c': g.c.last()})
    hc = (w.o + w.h + w.l + w.c) / 4
    ho = hc.copy()
    for i in range(1, len(ho)):
        ho.iloc[i] = (ho.iloc[i - 1] + hc.iloc[i - 1]) / 2
    done = (hc < ho).shift(1).reindex(p).fillna(False).astype(bool).set_axis(d.index)   # previous candle, known all period
    part = ((g.o.transform('first') + g.h.cummax() + g.l.cummin() + d.c) / 4 < ho.reindex(p).set_axis(d.index))
    return done, part


trend = (x.adj < ema(x.adj, 50)) & (x.isortino < 0)
di = rules(bt, 'QQQ')['down+intra']
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=di, roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **kw: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | kw))[0].reindex(sess))
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final (down+intra)':40s} {run()}")
for name, red in (('monthly HA', ha('M')[0]), ('week-to-date HA', ha('W-FRI')[1]), ('month-to-date HA', ha('M')[1])):
    r = red.reindex(sess).fillna(False)
    print(f"{name} red on {red.mean() * 100:.0f}% of days")
    print(f"  {'calls: down+intra & ' + name + ' red':40s} {run(calls=di & red)}")
    print(f"  {'calls: down+intra & ' + name + ' green':40s} {run(calls=di & ~red)}")
    print(f"  {'calls: trend & ' + name + ' red':40s} {run(calls=trend & red)}")
    print(f"  {'puts: skip on ' + name + ' red':40s} {run(puts=~skip & ~r)}")
    print(f"  {'puts: skip on ' + name + ' green':40s} {run(puts=~skip & r)}")
