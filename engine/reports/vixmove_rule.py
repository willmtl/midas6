"""VIX/MOVE (equity vs bond fear) as a QQQ best-wheel rule: high fear = VIX/MOVE above its trailing 252-session pct
percentile (no look-ahead). Rules: no calls on high fear, higher-delta puts on high fear (own the rally), both."""
import dataclasses, json, pandas as pd
from engine import indicators as ind
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, stats
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
q, b = bt.t['QQQ'].ind, bt.t['QQQ'].bars
tv = lambda s: pd.DataFrame(json.load(open(f'engine/.cache/tv/{s}_D.json'))['bars']).set_index('date').close.rename(index=pd.Timestamp).reindex(q.index).ffill()
vm = tv('CBOE_VIX') / tv('TVC_MOVE')
sig = (q.adj < ind.ema(q.adj, 50)) & (q.adj < b.adj_open) & (q.isortino < 0)
V = {'best (no rule)': (sig, 0.20)}
for p in (0.7, 0.8, 0.9):
    hi = vm > vm.rolling(252, min_periods=120).quantile(p)
    V[f'p{p:.0%} no calls'] = (sig & ~hi, 0.20)
    for dl in (0.35, 0.50):
        V[f'p{p:.0%} put {dl}'] = (sig, hi.map({True: dl, False: 0.20}))
        V[f'p{p:.0%} no calls + put {dl}'] = (sig & ~hi, hi.map({True: dl, False: 0.20}))
res = {}
for name, (c, pdl) in V.items():
    e, log = wheel(bt, 'QQQ', c, True, pdl, dte=7, exp_same=True, cd=0.5)
    s = stats(e); res[name] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100,
                                   calls=sum(l[1] == 'sold C' for l in log), assigned=sum(l[1] == 'assigned' for l in log))
print(pd.DataFrame(res).T.round(2).to_string())
print('now VIX/MOVE %.1f, trailing p80 %.1f' % (vm.iloc[-1] * 100, vm.rolling(252).quantile(0.8).iloc[-1] * 100))
