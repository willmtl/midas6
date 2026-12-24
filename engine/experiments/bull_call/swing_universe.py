"""Does the swing entry (pullback10, 4% rule) only work on the top 100? (user, 2026-12-24) Shares, f 10%, marked daily from
the swing path, blended at w10% with the Guarded Stack + Shells, on: the top-100 trades (swing_entry.csv), the trades of names
ranked 101-300 only (in swing_entry_top300.csv but not in the top-100 file), and all top-300 trades.
Universe = pit_top(N): top N by prior-year dollar volume, $5B+ revenue (fewer than N names some years).
Usage: python -m engine.experiments.bull_call.swing_universe (after TOP=300 OUT=engine/.cache/swing_entry_top300.csv
python swing_dump.py in backend)"""
import numpy as np
import pandas as pd
from engine.experiments.bull_call.bull_call_swing2 import F, row, show, sess


def load(f):
    D = pd.read_csv(f, parse_dates=['d_in', 'd_out'])
    return D[(D.entry == 'pullback10') & D.rule.str.contains('4%') & (D.d_in >= '2020-01-01') & (D.d_in <= '2025-11-30')]


def sleeve(D):
    P = pd.Series(0., index=sess)
    for r in D.itertuples():
        p = np.r_[1., np.array(r.path.split(), float)]; days = sess[sess >= r.d_in][:len(p)]
        P = P.add(pd.Series(F * np.diff(p, prepend=1.)[:len(days)], index=days), fill_value=0)
    return D[['d_in', 'r']], P.reindex(sess).fillna(0)


A, W = load('engine/.cache/swing_entry.csv'), load('engine/.cache/swing_entry_top300.csv')
k = lambda D: D.t + D.d_in.astype(str)
X = W[~k(W).isin(k(A))]
print(f"top 100: {len(A)} trades on {A.t.nunique()} names; ranks 101-300 only: {len(X)} on {X.t.nunique()}; top 300: {len(W)}")
show([row('top 100', *sleeve(A)), row('ranks 101-300 only', *sleeve(X)), row('top 300', *sleeve(W))])
