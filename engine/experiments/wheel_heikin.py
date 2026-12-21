"""Heikin-Ashi candles on QQQ (adjusted OHLC) in the final wheel: as the call signal's intraday leg (HA red instead of
close < open), on top of down+intra, n red HA candles in a row; and as a put filter (skip new puts on red / green HA).
HA close = (O + H + L + C) / 4, HA open = mean of the previous HA open and close. IS <= 2023, OOS 2024+."""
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
hc = (b.open + b.high + b.low + b.close) * k / 4
ho = hc.copy()
for i in range(1, len(ho)):
    ho.iloc[i] = (ho.iloc[i - 1] + hc.iloc[i - 1]) / 2
red = hc < ho
run_red = red.groupby((~red).cumsum()).cumsum()                     # red candles in a row
trend = (x.adj < ema(x.adj, 50)) & (x.isortino < 0)
di = rules(bt, 'QQQ')['down+intra']
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=di, roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **kw: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | kw))[0].reindex(sess))
print(f"HA red on {red.mean() * 100:.0f}% of days")
print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final (down+intra)':36s} {run()}")
print(f"  {'calls: trend & HA red':36s} {run(calls=trend & red)}")
print(f"  {'calls: down+intra & HA red':36s} {run(calls=di & red)}")
print(f"  {'calls: down+intra | (trend & HA red)':36s} {run(calls=di | (trend & red))}")
for n in (2, 3):
    print(f"  {f'calls: trend & {n}+ red HA in a row':36s} {run(calls=trend & (run_red >= n))}")
print(f"  {'calls: HA red only (no trend)':36s} {run(calls=red)}")
r = red.reindex(sess).fillna(False)
print(f"  {'puts: skip on HA red':36s} {run(puts=~skip & ~r)}")
print(f"  {'puts: skip on HA green':36s} {run(puts=~skip & r)}")
print(f"  {'puts: skip on 3+ red HA in a row':36s} {run(puts=~skip & ~(run_red.reindex(sess).fillna(0) >= 3))}")
