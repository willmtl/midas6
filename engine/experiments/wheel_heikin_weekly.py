"""Weekly Heikin-Ashi on QQQ (adjusted OHLC, weeks ending on their last session) in the final wheel. A week's colour is
known at its last close and applies from that close until the next week closes (no look-ahead). Used as the call
signal's intraday leg, on top of down+intra, and as a put filter. IS <= 2023, OOS 2024+."""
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
wk = d.groupby(d.index.to_period('W-FRI'))
w = pd.DataFrame({'o': wk.o.first(), 'h': wk.h.max(), 'l': wk.l.min(), 'c': wk.c.last()})
w.index = wk.c.apply(lambda s: s.index[-1])                          # week ends on its last session
if d.index[-1].dayofweek < 4:                                         # unfinished last week (data ends on a Monday)
    w = w.iloc[:-1]
hc = (w.o + w.h + w.l + w.c) / 4
# + b.high + b.low + b.close) * k / 4
ho = hc.copy()
for i in range(1, len(ho)):
    ho.iloc[i] = (ho.iloc[i - 1] + hc.iloc[i - 1]) / 2
wred = hc < ho
wrun = wred.groupby((~wred).cumsum()).cumsum()
red = wred.reindex(x.index).ffill().fillna(False).astype(bool)
run_red = wrun.reindex(x.index).ffill().fillna(0)                     # red candles in a row
trend = (x.adj < ema(x.adj, 50)) & (x.isortino < 0)
di = rules(bt, 'QQQ')['down+intra']
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=di, roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **kw: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | kw))[0].reindex(sess))
print(f"weekly HA red on {red.mean() * 100:.0f}% of days")
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final (down+intra)':36s} {run()}")
print(f"  {'calls: trend & wHA red':36s} {run(calls=trend & red)}")
print(f"  {'calls: down+intra & wHA red':36s} {run(calls=di & red)}")
print(f"  {'calls: down+intra & wHA green':36s} {run(calls=di & ~red)}")
print(f"  {'calls: down+intra | (trend & wHA red)':36s} {run(calls=di | (trend & red))}")
print(f"  {'calls: trend & 2+ red wHA in a row':36s} {run(calls=trend & (run_red >= 2))}")
print(f"  {'calls: wHA red only (no trend)':36s} {run(calls=red)}")
r = red.reindex(sess).fillna(False)
print(f"  {'puts: skip on wHA red':36s} {run(puts=~skip & ~r)}")
print(f"  {'puts: skip on wHA green':36s} {run(puts=~skip & r)}")
print(f"  {'puts: skip on 2+ red wHA in a row':36s} {run(puts=~skip & ~(run_red.reindex(sess).fillna(0) >= 2))}")
