# List 12 #55: silver underreacting when gold and industrial metals move together. Daily adjusted closes of SLV, GLD and
# DBB (base-metals futures ETF: copper, aluminium, zinc). Normal reaction: rolling 250-session OLS of SLV's 5-session
# return on GLD's and DBB's 5-session returns (past only, fit up to the day before). Signal day: GLD and DBB 5-session
# returns share a sign and each is beyond 0.5 of its own rolling sd; underreaction = SLV's 5-session return short of
# the fitted value by more than 1 residual sd (in the direction of the move). Trade SLV in the move's direction from the
# signal close for 5 and 10 sessions; days are thinned to one signal per 5 sessions. Controls: all same-direction days
# (no underreaction filter) and SLV's own 5-session momentum on those days. Output: engine/reports/slv_underreact.txt
import numpy as np, pandas as pd
from engine.experiments.l12c.common import px, line
P = px('SLV', 'GLD', 'DBB').dropna()
r5 = P.pct_change(5)
W = 250
a = np.full(len(P), np.nan); b1 = a.copy(); b2 = a.copy(); sres = a.copy()
for i in range(W + 5, len(P)):
    h = r5.iloc[i - W:i].dropna()          # overlapping 5-session returns: fine for a point fit, not for inference
    X = np.c_[np.ones(len(h)), h.GLD, h.DBB]
    coef = np.linalg.lstsq(X, h.SLV.values, rcond=None)[0]
    a[i], b1[i], b2[i] = coef; sres[i] = (h.SLV.values - X @ coef).std()
fit = a + b1 * r5.GLD + b2 * r5.DBB
sd = r5.rolling(W).std().shift(1)
same = (np.sign(r5.GLD) == np.sign(r5.DBB)) & (r5.GLD.abs() > .5 * sd.GLD) & (r5.DBB.abs() > .5 * sd.DBB)
dirn = np.sign(r5.GLD)
gap = (r5.SLV - fit) * dirn                    # < 0: silver lagged the move
under = same & (gap < -pd.Series(sres, P.index))
def thin(m):
    out, last = [], -10
    for k in np.flatnonzero(m.fillna(False).values):
        if k - last >= 5: out.append(k); last = k
    return P.index[out]
out = [f'sessions {len(P)} ({P.index[0]:%Y-%m}..{P.index[-1]:%Y-%m}); latest betas gold {b1[-1]:.2f} base metals {b2[-1]:.2f}; '
       f'same-direction days {int(same.sum())}, underreaction days {int(under.sum())}', 'pnl in bp of SLV traded in the metals move direction']
for n in (5, 10):
    f = P.SLV.shift(-n) / P.SLV - 1
    for nm, m in (('underreaction', under), ('all same-direction', same)):
        d = thin(m); out.append(line(f'{nm} {n}d', (f * dirn).loc[d] * 1e4))
    d = thin(same); out.append(line(f'SLV momentum on same-dir {n}d', (f * np.sign(r5.SLV)).loc[d] * 1e4))
print('\n'.join(out)); open('engine/reports/slv_underreact.txt', 'w').write('\n'.join(out) + '\n')
