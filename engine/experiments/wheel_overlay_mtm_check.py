"""Placebo and beta check of the daily-marked 7-day survivors of wheel_overlay_mtm (held shares with no call open): the
same structure on every held-no-call day (gate 'all'), and 30 placebos that keep random held-no-call days at the gate's
rate. Edge = CAGR points vs the final wheel's leverage frontier at the same max drawdown (wheel_overlay_mtm.edge)."""
import numpy as np
import pandas as pd
from engine.experiments.wheel_overlay_mtm import STRUCT, TR, SIT, GATE, IS, OOS, chain, mtm, edge, fs

rng = np.random.default_rng(0)
for st, gate in (('short put 0.20', 'ATM put IV > call IV'), ('bull put 0.20/0.05', 'ATM put IV > call IV'),
                 ('risk reversal 0.20/0.20', 'EMA50 down')):
    sit = SIT['held no call']
    run = lambda m: mtm(STRUCT[st], 7, chain(TR[st, 7], m), 2)
    v, a = run(sit & GATE[gate]), run(sit)
    rate = (sit & GATE[gate]).sum() / sit.sum()
    pl = [edge(run(sit & pd.Series(rng.random(len(sit)) < rate, sit.index)), 'all') for _ in range(30)]
    e = edge(v, 'all')
    print(f"{st} 7d x2 held no call | {gate}: {fs(v)} edge {e:+.2f} IS {edge(v[IS], 'is'):+.2f} OOS {edge(v[OOS], 'oos'):+.2f} | "
          f"all days: {fs(a)} edge {edge(a, 'all'):+.2f} OOS {edge(a[OOS], 'oos'):+.2f} | placebo mean {np.mean(pl):+.2f} "
          f"95th {np.percentile(pl, 95):+.2f} p {(np.array(pl) >= e).mean():.2f}", flush=True)
