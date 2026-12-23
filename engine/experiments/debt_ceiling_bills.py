# Debt-ceiling bill kink (list 8 #5): yield gap between bills maturing just after vs just before the projected X-date,
# from Treasury constant-maturity bill rates (4/8/13/17/26/52 wk, coupon equivalent; per-CUSIP FedInvest prices returned
# 403). On each impasse day: the longest tenor maturing before X and the shortest maturing >= 7 days after X; gap = their
# spread minus that pair's median spread over the 250 sessions before the impasse (normal curve slope). Signal = first day
# the abnormal gap >= 15 bp. Does it mark when SPY put spreads would help? SPY return and max drawdown from the signal to
# the resolution (and 20 sessions on) vs from impasse start to the signal; stack (live 'A+3D take 4x, wait') where it
# exists. Scored per impasse; IS = 2011-23 (2021, 2023 inside the stack's 2020-23), OOS = 2025.
# Output: engine/reports/debt_ceiling_bills.txt
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments._list8 import tbills
# (limit binding / extraordinary measures, projected X-date(s), resolution signed) - public record
IMP = [('2011-05-16', ['2011-08-02'], '2011-08-02'), ('2013-05-20', ['2013-10-17'], '2013-10-17'),
       ('2015-03-16', ['2015-11-03'], '2015-11-02'), ('2017-03-16', ['2017-10-02'], '2017-09-08'),
       ('2019-03-04', ['2019-09-06'], '2019-08-02'), ('2021-08-02', ['2021-10-18', '2021-12-15'], '2021-12-16'),
       ('2023-01-19', ['2023-06-01', '2023-06-05'], '2023-06-03'), ('2025-01-21', ['2025-08-15'], '2025-07-04')]
B = tbills()
spy = D.bars('SPY', start='2010-01-01').adj_close
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
def pair(d, X):
    ten = [t for t in B.columns if B.at[d, t] == B.at[d, t]]
    pre = [t for t in ten if d + pd.Timedelta(days=t) < X]; post = [t for t in ten if d + pd.Timedelta(days=t) >= X + pd.Timedelta(days=7)]
    return (pre[-1], post[0]) if pre and post else None
def mdd(s): return (s / s.cummax() - 1).min() * 100 if len(s) > 1 else np.nan
def ret(s): return (s.iloc[-1] / s.iloc[0] - 1) * 100 if len(s) > 1 else np.nan
out = ['abnormal gap = bill after X minus bill before X, less the pair\'s pre-impasse median (bp); signal = first day >= 15 bp',
       'SPY % : return / maxDD from impasse start to signal | signal to resolution | signal +20 sessions ; stack same where available']
for a, Xs, r in IMP:
    a, r = pd.Timestamp(a), pd.Timestamp(r)
    days = B.index[(B.index >= a) & (B.index <= r)]
    pre = B[(B.index < a)].tail(250)
    g = {}
    for d in days:
        X = next((pd.Timestamp(x) for x in Xs if pd.Timestamp(x) > d), None)
        p = pair(d, X) if X is not None else None
        if p is None: continue
        g[d] = (B.at[d, p[1]] - B.at[d, p[0]] - (pre[p[1]] - pre[p[0]]).median()) * 100
    g = pd.Series(g)
    sig = g[g >= 15].index.min() if len(g) else pd.NaT
    s = spy[(spy.index >= a) & (spy.index <= r)]
    line = f"{a.date()}..{r.date()} X {','.join(Xs)} | gap days {len(g)}, max {g.max():.0f} bp on {g.idxmax().date() if len(g) else '-'} | "
    if pd.isna(sig): out.append(line + f"no signal | SPY whole impasse {ret(s):+.1f} / {mdd(s):.1f}"); continue
    s1, s2 = s[:sig], s[sig:]
    k = spy.index.get_loc(spy.index[spy.index >= sig][0]); s3 = spy.iloc[k:k + 21]
    line += (f"signal {sig.date()} ({(r - sig).days}d before resolution) | SPY pre {ret(s1):+.1f}/{mdd(s1):.1f} "
             f"post {ret(s2):+.1f}/{mdd(s2):.1f} +20 {ret(s3):+.1f}/{mdd(s3):.1f}")
    e = E[(E.index >= a) & (E.index <= r)]
    if len(e) > 1: line += f" | stack pre {ret(e[:sig]):+.1f}/{mdd(e[:sig]):.1f} post {ret(e[sig:]):+.1f}/{mdd(e[sig:]):.1f}"
    out.append(line)
v = spy.pct_change().rolling(40).apply(lambda x: (np.cumprod(1 + x) / np.maximum.accumulate(np.cumprod(1 + x)) - 1).min() * 100, raw=True)
out.append(f'\nreference: SPY 40-session maxDD, all windows 2011-25: median {v.median():.1f}, 25th pct {v.quantile(.25):.1f}')
print('\n'.join(out)); open('engine/reports/debt_ceiling_bills.txt', 'w').write('\n'.join(out) + '\n')
