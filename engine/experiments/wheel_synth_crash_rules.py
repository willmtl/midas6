"""Crash rules on the synthetic 1999+ QQQ wheel (wheel_synth_crash.sim, calls on down days, m = 1.422):
(a) no calls while QQQ is X below its all-time high, just hold the assigned shares; (b) same, and when flat buy shares
instead of selling a put; (c) puts on L x cash while X below the high (cash below zero pays the T-bill + 1%)."""
import numpy as np
import pandas as pd
from engine.experiments.wheel_synth_crash import S, iv, r, norm, bs, st, T

M = 1.422
dd = S / S.cummax() - 1


def sim(start, end=None, x=None, buy=False, lev=1.0):
    s, v, rr, g = S[start:end], iv[start:end] * M, r[start:end], dd[start:end]
    cash, sh, opt, eq = 1.0, 0.0, None, []
    for i, d in enumerate(s.index):
        p, deep = s.iloc[i], x is not None and g.iloc[i] <= -x
        cash *= 1 + (rr.iloc[i] + (0.01 if cash < 0 else 0)) / 252
        if opt and i >= opt[2]:
            k, right, _, n = opt
            if right == 'P' and p < k: cash -= k * n; sh += n
            if right == 'C' and p > k: cash += k * sh; sh = 0
            opt = None
        if opt is None and i + 5 < len(s):
            sv, ri = v.iloc[i], rr.iloc[i]
            if sh == 0 and deep and buy:
                sh = cash / p; cash = 0.0
            elif sh == 0:
                k = p * np.exp(-norm.inv_cdf(0.80) * sv * np.sqrt(T) + (ri + sv * sv / 2) * T)
                n = (lev if deep else 1.0) * cash / k; cash += bs(p, k, sv, ri, 'P') * n; opt = (k, 'P', i + 5, n)
            elif (not deep or lev != 1.0) and p < s.iloc[i - 1]:                  # (c) keeps its calls
                k = p * np.exp((ri + sv * sv / 2) * T); cash += bs(p, k, sv, ri, 'C') * sh; opt = (k, 'C', i + 5, sh)
        eq.append(cash + sh * p - (max(opt[0] - p, 0) * opt[3] if opt and opt[1] == 'P' else max(p - opt[0], 0) * sh if opt else 0))
    return pd.Series(eq, s.index)


eras = (('1999-03..2026', '1999-03-10', None), ('dot-com 2000-03..2006', '2000-03-10', '2006-12-31'),
        ('GFC 2007-10..2012', '2007-10-31', '2012-12-31'), ('2020-03..2026', '2020-03-02', None))
print('cagr / sharpe / max dd by era; QQQ below its all-time high: ' + ', '.join(f"{x:.0%} on {(dd['2000':] <= -x).mean():.0%} of days" for x in (.3, .4, .5)))
rules = [('wheel', {})] + [(f'no calls when {x:.0%} down', dict(x=x)) for x in (.3, .4, .5)] \
    + [(f'no calls + buy shares when {x:.0%} down', dict(x=x, buy=True)) for x in (.3, .4, .5)] \
    + [(f'puts x{L} when {x:.0%} down', dict(x=x, lev=L)) for x in (.1, .3) for L in (1.5, 2.0)] \
    + [(f'puts x{L} always', dict(x=0.0, lev=L)) for L in (1.2, 1.3, 1.5)]
for name, kw in rules:
    print(f"  {name:36s} " + " | ".join(st(sim(a, b, **kw)) for _, a, b in eras))
print(f"  {'buy and hold QQQ':36s} " + " | ".join(st(S[a:b]) for _, a, b in eras))
print('eras: ' + ', '.join(e[0] for e in eras))
