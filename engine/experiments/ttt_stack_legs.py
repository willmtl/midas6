"""Per-leg daily P&L of the live stack (A+3D take 4x, wait) for things_to_try 25 / 54 / 58: runs stack_iter_check.py's
build (cached QQQ EOD chains, no fetch) and saves each leg's daily return, held mask and cash-secured need to
engine/.cache/studies/ttt_stack_legs.parquet. Leg return = leg $ P&L / wheel-alone equity (stack_realism.comp convention):
  wheel, A (held-shares put spread), D (3x weekly double calendar), H (2/8% put spread, take 4x), adj (assignment to next
  open), mgn (margin interest on share-held days); tot = sum, compounded, 1x (no 1.25x leverage).
shortcut: the late-take L leg (wheel_intraday_late_rows.csv, intraday chains) is not cached; it is not in this variant.
Report writes of the exec'd scripts go to /dev/null.
  deck-stack exec backend -- env PYTHONPATH=/app python -u -W ignore engine/experiments/_run_cached.py engine/experiments/ttt_stack_legs.py"""
import os
import builtins, numpy as np, pandas as pd
_open, _csv = builtins.open, pd.read_csv
builtins.open = lambda f, m='r', *a, **k: _open('/dev/null' if 'w' in m or 'a' in m else f, m, *a, **k)
pd.read_csv = lambda f, *a, **k: (pd.DataFrame(columns=['d', 'f', 'x', 'kind', 'tot', 'k']).astype({'d': 'datetime64[ns]'})
                                  if 'wheel_intraday_late_rows' in str(f) else _csv(f, *a, **k))
s = _open('engine/experiments/stack_iter_check.py').read()
s = s[:s.index('W20 = []')]
NM = 'A+3D take 4x, wait'
_rep, os.replace = os.replace, lambda a, b: None  # writes go to /dev/null, so the atomic .tmp never exists
exec(s)
builtins.open, os.replace = _open, _rep
e0 = e.shift(1).bfill()
pA_, pD_, pH_ = pA, 3 * D0, spread(fr=F3, k=4)[0]
adj = assign_adj(False, False)
deb = (0.03 + 0.02) * held * (rate + 0.015 / 252)
out = pd.DataFrame({'S': S, 'wheel': e.pct_change().fillna(0), 'A': pA_.diff().fillna(0) / e0, 'D': pD_.diff().fillna(0) / e0,
                    'H': pH_.diff().fillna(0) / e0, 'adj': adj.diff().fillna(0) / e0, 'mgn': -deb, 'held': held.astype(float),
                    'need': need(True, False, False), 'G': G[NM] / G[NM].iloc[0]})
out['tot'] = out[['wheel', 'A', 'D', 'H', 'adj', 'mgn']].sum(axis=1)
chk = (1 + out.tot).cumprod()
print('rebuild vs G max rel diff', float((chk / out.G - 1).abs().max()))
_tmp = str('engine/.cache/studies/ttt_stack_legs.parquet') + ".tmp"
out.to_parquet(_tmp)
os.replace(_tmp, 'engine/.cache/studies/ttt_stack_legs.parquet')
print(out.describe().T.to_string())
