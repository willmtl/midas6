"""Put delta for the QQQ best wheel with 0.50 calls: constant 0.10-0.50, and by trend / regime / vol."""
import dataclasses, numpy as np, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
x = bt.t['QQQ'].ind
sig = rules(bt, 'QQQ')['down+intra']
up = (x.adj > x.ema50) & (x.isortino > 0)
bear = bt.regime.reindex(x.index).isin(('bear', 'strong_bear'))
rv = x.adj.pct_change().rolling(20).std(); hv = rv > rv.rolling(252).median()
s = lambda c, a, b: pd.Series(np.where(c, a, b), x.index)
P = {f'{p:.2f}': p for p in (0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50)}
P |= {'0.50 uptrend else 0.25': s(up, .5, .25), '0.40 uptrend else 0.25': s(up, .4, .25), '0.15 bear else 0.25': s(bear, .15, .25),
      '0.35 high vol else 0.25': s(hv, .35, .25), '0.15 high vol else 0.25': s(hv, .15, .25), '0.35 bear else 0.25': s(bear, .35, .25)}
res = {}
for k, p in P.items():
    e, log = wheel(bt, 'QQQ', sig, True, p, dte=7, exp_same=True, cd=0.5)
    res[k] = {m: round(v * (1 if m == 'sharpe' else 100), 2) for m, v in stats(e).items()} | {
        'assigned': sum(l[1] == 'assigned' for l in log), '2026 off peak': round((e['2026'].iloc[-1] / e['2026'].max() - 1) * 100, 1),
        'in shares %': round(e.attrs['days_in_shares'] / len(e) * 100)}
df = pd.DataFrame(res).T
df.to_csv('engine/reports/put_delta.csv'); print(df.to_string())
