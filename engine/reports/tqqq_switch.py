"""QQQ wheel that sells its put on TQQQ instead when flat and a condition holds (stays in that name until called away).
QQQ's call signal, 0.50 calls, 7-day, resale at expiry close."""
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ', 'TQQQ')), '2020-03-02')
x = bt.t['QQQ'].ind
sig = rules(bt, 'QQQ')['down+intra']
rv = x.adj.pct_change().rolling(20).std()
lowv = rv < rv.rolling(252).median()
up = x.adj > ind.ema(x.adj, 200)
off = 1 - x.adj / x.adj.cummax()
rate = pd.Series(bt.rate).reindex(x.index).ffill().shift(1)   # FRED DTB3 for day d is published after the close: use the prior value
C = {'never (QQQ only)': pd.Series(False, x.index), 'always (TQQQ only)': pd.Series(True, x.index),
     'SPY strong_bull': bt.regime.reindex(x.index) == 'strong_bull', 'QQQ > EMA200': up, 'low vol': lowv,
     '> EMA200 and low vol': up & lowv, '> EMA200 and EMA50 > EMA200': up & (x.ema50 > ind.ema(x.adj, 200)),
     '>15% off high and low vol': (off > .15) & lowv, 'rates not rising': (rate - rate.shift(63) <= .0025),
     '> EMA200 and rates not rising': up & (rate - rate.shift(63) <= .0025)}
res = {}
for k, c in C.items():
    e, log = wheel(bt, 'QQQ', sig, True, dte=7, exp_same=True, cd=0.5, switch=('TQQQ', c))
    s = stats(e)
    res[k] = {m: round(v * (1 if m == 'sharpe' else 100), 2) for m, v in s.items()} | {
        'cond %days': round(c.mean() * 100), '2026 off peak': round((e['2026'].iloc[-1] / e['2026'].max() - 1) * 100, 1)}
df = pd.DataFrame(res).T
df.to_csv('engine/reports/tqqq_switch.csv'); print(df.to_string())
