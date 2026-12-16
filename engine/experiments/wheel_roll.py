"""+roll expiry on the final wheel (QQQ, 0.20-delta 7-day puts, 0.50 calls, down+intra, earnings skip), $208,623: the
+roll buy-back normally resells a fresh ~7-day put; here it resells in the closed put's own expiration when that put had
lo..hi calendar days left (`roll_exp`), else the usual 7-day put. Arg `out`: resell further out (`roll_dte`) and/or at another delta (`roll_pd`) instead.
Arg `more`: stricter profit, days-left / strike-distance / small-drop gates (`roll_if`), take-profit on puts.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/wheel_roll.py [out]"""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208623   # 300k CAD in USD on 2026-12-11
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
blk = earnings_block(pd.DatetimeIndex(bt.sessions))
W = lambda **k: wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, **{'pd_': 0.20, 'dte': 7, 'exp_same': True, 'cd': 0.5, 'cap': CAP, 'puts': ~blk, **k})
import sys
L = lambda d, o: (o['expiration'] - d).days               # calendar days left on the open put
MORE = {f'roll while the put ask < {c}x premium': dict(roll_cap=c) for c in (0.9, 0.75, 0.5)} \
     | {f'roll only with >= {n} days left': dict(roll_if=lambda d, o, s, n=n: L(d, o) >= n) for n in (2, 3, 4, 5)} \
     | {f'roll only with <= {n} days left': dict(roll_if=lambda d, o, s, n=n: L(d, o) <= n) for n in (3, 4)} \
     | {f'roll only within {x:.0%} of the strike': dict(roll_if=lambda d, o, s, x=x: s < o['strike'] * (1 + x)) for x in (0.01, 0.02, 0.03, 0.05)} \
     | {f'roll only on a drop under {x:.1%}': dict(roll_if=lambda d, o, s, x=x: s >= o['spot'] * (1 - x)) for x in (0.005, 0.01)} \
     | {f'+ take profit on puts at {x:.0%} of premium': dict(take=x, take_rights='P') for x in (0.5, 0.25, 0.1)}
V = {'final wheel (roll out to 7 days)': {}} | (MORE if 'more' in sys.argv else {f'roll while the put ask < {c}x premium': dict(roll_cap=c) for c in (1.5, 2, 3, 5, 1e9)} if 'cap' in sys.argv else {f'roll once {x:.1%} below the sale level': dict(roll_th=x) for x in (0.005, 0.01, 0.02, 0.03, 0.05)} if 'th' in sys.argv else ({f'roll out to {n} days': dict(roll_dte=n) for n in (10, 14, 21, 30)} | {f'roll to delta {p}': dict(roll_pd=p) for p in (0.10, 0.15, 0.25, 0.30)}
                                                  | {'roll to 14 days, delta 0.15': dict(roll_dte=14, roll_pd=0.15), 'roll to 14 days, delta 0.25': dict(roll_dte=14, roll_pd=0.25)}) if 'out' in sys.argv else
     {k: dict(roll_exp=r) for k, r in {'same expiry always': (0, 99), 'same expiry if >= 3 days left': (3, 99), 'same expiry if >= 5 days left': (5, 99),
                                        'same expiry if <= 2 days left': (0, 2), 'same expiry if <= 4 days left': (0, 4)}.items()})
res = {}
for k, r in V.items():
    e, log = W(**r); s = stats(e)
    res[k] = dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100, c2020_22=s['cagr 2020-22'] * 100, c2023=s['cagr 2023+'] * 100,
                  rolls=sum(x[1] == 'rolled' for x in log), assigned=sum(x[1] == 'assigned' for x in log))
print(pd.DataFrame(res).T.round(2).to_string())
