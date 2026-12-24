"""Sharpe-3 round 43: rebuilt stack legs (ttt_stack_legs.py prelude, cached chains). Backlog 9: vol-of-vol gate on the weekly double
calendar (no new calendar when the 21d std of daily log VXN changes, shifted, is above its IS q quantile); backlog 2: broken-wing put
butterfly in place of the monthly put spread (long lo / 2x short mid / long far = spread(lo, mid) - spread(mid, far), no take profit).
Each variant is written as a wheel-equivalent column (live wheel leg + new leg - live leg) to _wheel_r43.csv, so
backend/sharpe3_round41.py _wheel_r43.csv swaps it into the four-signal portfolio. Its "wheel alone" column is then not meaningful.
  deck-stack exec backend -- env PYTHONPATH=/app python -u -W ignore engine/experiments/_run_cached.py engine/experiments/sharpe3_legs_r43.py"""
import os
import builtins, numpy as np, pandas as pd
_open, _csv = builtins.open, pd.read_csv
builtins.open = lambda f, m='r', *a, **k: _open('/dev/null' if 'w' in m or 'a' in m else f, m, *a, **k)
pd.read_csv = lambda f, *a, **k: (pd.DataFrame(columns=['d', 'f', 'x', 'kind', 'tot', 'k']).astype({'d': 'datetime64[ns]'})
                                  if 'wheel_intraday_late_rows' in str(f) else _csv(f, *a, **k))
s = _open('engine/experiments/stack_iter_check.py').read()
s = s[:s.index('W20 = []')]
_rep, os.replace = os.replace, lambda a, b: None  # writes go to /dev/null, so the atomic .tmp never exists
exec(s)
builtins.open, os.replace, pd.read_csv = _open, _rep, _csv
e0 = e.shift(1).bfill()
w0 = e.pct_change().fillna(0)
IS_ = pd.DatetimeIndex(sess) <= '2022-12-31'
out = {}
vxn = pd.read_csv('_vxn.csv', index_col=0, parse_dates=True).value.reindex(pd.DatetimeIndex(sess)).ffill()
vov = np.log(vxn).diff().rolling(21).std().shift(1)
for q in (.7, .8, .9):
    on = set(vov.index[vov <= vov[IS_].quantile(q)])
    out[f'calendar vol-of-vol gate q{q}'] = w0 + (3 * calendar(0.15, 30, on=on) - 3 * D0).diff().fillna(0) / e0
    print('calendar', q, 'done', flush=True)
H4 = spread(fr=F3, k=4)[0]
for lo, mid, far in ((.02, .05, .10), (.02, .06, .12), (.03, .06, .12)):
    fly = spread(lo=lo, so=mid, fr=F3)[0] - spread(lo=mid, so=far, fr=F3)[0]
    out[f'butterfly {lo:.0%}/{mid:.0%}/{far:.0%}'] = w0 + (fly - H4).diff().fillna(0) / e0
    print('fly', lo, mid, far, 'done', flush=True)
out['put spread no take profit'] = w0 + (spread(fr=F3)[0] - H4).diff().fillna(0) / e0
pd.DataFrame(out).to_csv('_wheel_r43.csv')
