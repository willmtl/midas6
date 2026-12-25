"""Bull call spreads with both legs picked by delta, not % from spot (user, 2026-12-24: "percentage is generally a bad
idea"). Same trades and machinery as bull_call_swing2 (daily marks, real bid/ask exits): expiry nearest 30 / 45 / 60 days,
long leg delta 0.5 / 0.7 / 0.85, short leg delta 0.2 / 0.3, exit at the swing's own exit, at expiry, or at 50% of max profit.
Every sleeve is scaled to the shares sleeve's IS daily risk (as in bull_call_ivr 5), then blended at w10%; the rule is picked
on b_IS only, OOS read once. Benchmark: the same trades in shares.
Long expiries: MAXDTE=200 DTES=90,120,180 (chains fetched to 200d at entry and exit, own cache).
Usage: QUOTE=15:50 TK=QQQ THREADS=1 python -u -m engine.experiments.bull_call.bull_call_delta_spread"""
import os
import pandas as pd
from engine.experiments.bull_call.bull_call_swing2 import T, run, row, show, sess
from engine.experiments.bull_call.bull_call_ivr import shares, book

isx = sess < pd.Timestamp('2024-01-01')
V = {f"{dte}d long d{a} short d{b} {ex}": (dte, a, b, ex, True)
     for dte in map(int, os.environ.get('DTES', '30,45,60').split(',')) for a in (.5, .7, .85) for b in (.2, .3) for ex in ('swing', 'expiry', 'tp50')}
res = run(T, V)
MH = {i: shares(r) for i, r in zip(T.index, T.itertuples())}
sd = book(MH, list(T.index))[1][isx].std()
rows = []
for k, (d, P) in res.items():
    rows.append(row(k, d, P * sd / P[isx].std()))
rows.sort(key=lambda x: -x[10])
print(f"{len(T)} trades; sleeves scaled to the shares' IS risk")
show([row('all shares', *book(MH, list(T.index)))] + rows[:15])
print(f"\nPicked on b_IS: {rows[0][0]}; worst: {rows[-1][0]} {rows[-1][9]:.2f}")
pick = res[rows[0][0]][0]
print(f"shares on the pick's {len(pick)} trades:"); show([row('shares, same trades', *book(MH, list(pick.index))), rows[0]])
