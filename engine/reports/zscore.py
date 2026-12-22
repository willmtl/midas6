"""Call-signal third leg: DD score < 0 vs z-score of the price (and of price / SPY) over 20 / 50 sessions.
EMA50 and red-day legs kept. QQQ best wheel (put 0.20, call 0.50, 7-day); 7 names + RKLB with put 0.20, call 0.20."""
import os
import dataclasses, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, stats
T = ('SPY', 'QQQ', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA', 'RKLB')
bt = Backtest(dataclasses.replace(Config(), universe=T), '2020-03-02')
z = lambda s, n: (s - s.rolling(n).mean()) / s.rolling(n).std()
res = {}
for tk in T[1:]:
    x, b = bt.t[tk].ind, bt.t[tk].bars
    base = (x.adj < ind.ema(x.adj, 50)) & (x.adj < b.adj_open)
    rel = x.adj / bt.spy_close.reindex(x.index)
    V = {'DD score < 0': base & (x.isortino < 0), 'no 3rd leg': base}
    for n in (20, 50):
        V |= {f'z{n} < -1': base & (z(x.adj, n) < -1), f'z{n} > -1': base & (z(x.adj, n) > -1), f'z{n} < -2': base & (z(x.adj, n) < -2),
              f'rel z{n} < -1': base & (z(rel, n) < -1), f'rel z{n} < 0': base & (z(rel, n) < 0)}
    cd = 0.5 if tk == 'QQQ' else 0.2
    for k, c in V.items():
        e, _ = wheel(bt, tk, c, True, 0.20, dte=7, exp_same=True, cd=cd)
        s = stats(e); res[(k, tk)] = (s['cagr'] * 100, s['sharpe'], s['max_dd'] * 100)
    print(tk, 'done', flush=True)
df = pd.DataFrame(res, index=['cagr', 'sharpe', 'dd']).T
_tmp = str('engine/reports/zscore.csv') + ".tmp"
df.to_csv(_tmp)
os.replace(_tmp, 'engine/reports/zscore.csv')
for m in df:
    t = df[m].unstack(); t['avg 7'] = t[list(T[2:9])].mean(axis=1)
    print(m, '\n', t.round(2).to_string(), flush=True)
