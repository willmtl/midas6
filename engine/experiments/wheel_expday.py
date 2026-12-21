"""Put expiry weekday: sell whenever the wheel would (any day), but only take a put expiring on one weekday, the one
nearest 7 days (so 4-10 days out); calls unchanged. QQQ had no Tue/Thu expiries before late 2022 (no put then, cash),
so compare 2023+ / OOS 2024+."""
import dataclasses
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
P0 = tied(lambda a, b: a if spread(a) <= spread(b) else b)
DAY = [None]
def pick(surf, *a, **k):
    if DAY[0] is not None and surf is not None and not surf.empty and surf.right.iloc[0] == 'P':
        surf = surf[pd.to_datetime(surf.expiration).dt.dayofweek == DAY[0]]
    return P0(surf, *a, **k)
WH.pick = pick
sess = pd.DatetimeIndex(bt.sessions)
base = dict(calls=WH.rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208_623, puts=~WH.earnings_block(bt.sessions))
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(WH.stats(v))
print('[all | 2023+ | OOS 2024+] cagr / sharpe / max dd', flush=True)
for i, k in [(None, 'any expiry (final)')] + list(enumerate(('Mon', 'Tue', 'Wed', 'Thu', 'Fri'))):
    DAY[0] = i
    e, log = WH.wheel(bt, 'QQQ', **base)[:2]
    e = e.reindex(sess)
    s = [x for x in log if str(x[1]) == 'sold P' and x[0] >= pd.Timestamp('2023-01-01')]
    dd = pd.Series([(x[4] - x[0]).days for x in s])
    print(f"{'puts expire ' + k if i is not None else k:24s} {f(e)} | {f(e['2022-12-30':])} | {f(e['2023-12-29':])} | puts 2023+ {len(s)}, days out mean {dd.mean():.1f}", flush=True)
