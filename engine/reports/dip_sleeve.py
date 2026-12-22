"""Idle-cash sleeve: buy QQQ (or each Mag 7 name, 1/7 slot each) once x% below its all-time high, sell when back at the high; T-bills otherwise."""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import stats
from engine.experiments.income_etfs import total_return   # adj_close is split-only: the held slot earns dividends
M7 = ('AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA', 'TSLA')
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ') + M7), '2020-03-02')
sess = bt.sessions; tb = pd.Series({d: bt.rate.get(d, 0) / 252 for d in sess})
def leg(tk, x, back=1):   # daily return of one slot: in the stock from x% off ATH until within back% of it
    a = bt.t[tk].ind.adj; off = (1 - a / a.cummax()) * 100
    pos, inn = [], False
    for d in off.index: inn = (off[d] >= x) if not inn else off[d] > back; pos.append(inn)
    pos = pd.Series(pos, off.index).shift(1, fill_value=False).reindex(sess).fillna(False)   # trade on the next session
    r = total_return(tk, "2019-01-01")[0].pct_change().reindex(sess).fillna(0)
    return r.where(pos, tb), pos.mean()
res = {'T-bills': (stats((1 + tb).cumprod()), 0)}
bh = total_return('QQQ', '2019-01-01')[0].reindex(sess); res['QQQ buy-hold'] = (stats(bh), 1)
for x in (10, 15, 20, 25, 30):
    r, t = leg('QQQ', x); res[f'QQQ {x}% off ATH'] = (stats((1 + r).cumprod()), t)
    L = [leg(k, x) for k in M7]; r = sum(l[0] for l in L) / 7; res[f'Mag7 {x}% off ATH'] = (stats((1 + r).cumprod()), sum(l[1] for l in L) / 7)
print(pd.DataFrame({k: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, time_in=t * 100) for k, (s, t) in res.items()}).T.round(2).to_string())
from engine.experiments.wheel import wheel, rules
m7 = sum(total_return(k, '2019-01-01')[0].pct_change().reindex(sess).fillna(0) for k in M7) / 7; print('Mag7 equal-weight buy-hold', {k: round(v, 2) for k, v in stats((1 + m7).cumprod()).items()})
w = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5)[0].pct_change().fillna(0)
for f in (0.18, 0.30):   # shortcut: fixed weights rebalanced daily; real idle cash is the leftover under one put contract (~18% at $300k)
    for name, r in [('T-bills', tb), ('QQQ 20%', leg('QQQ', 20)[0]), ('Mag7 20%', sum(leg(k, 20)[0] for k in M7) / 7), ('Mag7 30%', sum(leg(k, 30)[0] for k in M7) / 7)]:
        s = stats((1 + (1 - f) * w + f * r).cumprod()); print(f'wheel {1 - f:.0%} + {name} {f:.0%}', round(s['cagr'] * 100, 2), round(s['sharpe'], 2), round(s['max_dd'] * 100, 2))
