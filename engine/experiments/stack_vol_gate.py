"""Volatility filter on the wheel's new puts, inside the full live stack (user: "lets try volatility filter"), 2026-12-25.
No new wheel put on days the gate fires (earnings skip kept); everything else = stack_iter_check.py (held-shares put spread
follows the wheel's held days, so it moves too). VIX = FRED close of the prior session (16:15 print, after the 16:00 decision);
realized vol = QQQ 20-session close-to-close, annualised, at the decision close.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_vol_gate.py <gate>
gates: none, vix>25, vix>30, vix<15, vixpct>0.9 (VIX above 90% of its last 252 sessions), rv>0.30, vixjump (VIX 5d +30%)"""
import sys
import numpy as np
import pandas as pd
import engine.experiments.wheel as WH
from engine import data

G_ = sys.argv[-1]
vix = data.fred('VIXCLS').dropna()
_wheel = WH.wheel

def wheel(bt, tk, *a, puts=None, **k):
    sess = pd.DatetimeIndex(bt.sessions)
    v = vix.reindex(sess, method='ffill').shift(1)
    rv = bt.t[tk].ind.adj.reindex(sess).pct_change().rolling(20).std() * np.sqrt(252)
    off = {'none': v * 0 > 0, 'vix>25': v > 25, 'vix>30': v > 30, 'vix<15': v < 15,
           'vixpct>0.9': v > v.rolling(252, min_periods=126).quantile(0.9),
           'rv>0.30': rv > 0.30, 'vixjump': v / v.shift(5) > 1.3}[G_].fillna(False)
    print(f"gate {G_}: puts blocked on {off.mean():.1%} of sessions")
    return _wheel(bt, tk, *a, puts=(True if puts is None else puts) & ~off, **k)

WH.wheel = wheel
s = open('engine/experiments/stack_iter_check.py').read()
s = s.replace("open('engine/reports/stack_iter_check.txt', 'a').write('\\n'.join(out) + '\\n')\n", "")
s = s.replace('"reports/stack_realism.txt", "reports/stack_iter_check.txt"', '"/dev/null", "/dev/null"')
exec(s)
