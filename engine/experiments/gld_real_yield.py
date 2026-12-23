# GLD when real yields fall while nominal yields barely move (breakevens rising offsets it). FRED DFII10 (10y TIPS real),
# T10YIE (10y breakeven), DGS10 (10y nominal), DTWEXBGS (broad dollar), CSVs curl'd into engine/.cache/fred.
# Signal on 5-session changes known at day d (FRED value for d is out the next morning): enter at the close of d+1,
# GLD forward return over h sessions. Events de-overlapped (next event >= h sessions later).
#   decomp: real <= -10bp and |nominal| <= 5bp      nominal: nominal <= -10bp (the simple falling-rate rule)
#   decomp_only / nominal_only: the cases one rule takes and the other doesn't
# Dollar control: GLD return minus beta x dollar return over the same hold (beta from the prior 252 sessions), and the
# events split by the dollar's own 5-session change before entry. Pre 2006-2019 | IS 2020-23 | OOS 2024+.
# Output: engine/reports/gld_real_yield.txt
import numpy as np, pandas as pd
import engine.data as D

rd = lambda s: pd.read_csv(f'engine/.cache/fred/{s}.csv', parse_dates=['observation_date'], index_col=0).iloc[:, 0].apply(pd.to_numeric, errors='coerce')
g = D.bars('GLD').close
cal = g.index
F = pd.concat({s: rd(s) for s in ('DFII10', 'T10YIE', 'DGS10', 'DTWEXBGS')}, axis=1).reindex(cal).ffill()
ch = F.diff(5)
ret = np.log(g).diff(); usd = np.log(F.DTWEXBGS).diff()
beta = (ret.rolling(252).cov(usd) / usd.rolling(252).var()).shift(1)
sig = {'decomp': (ch.DFII10 <= -.10) & (ch.DGS10.abs() <= .05),
       'nominal': ch.DGS10 <= -.10}
sig['decomp_only'] = sig['decomp'] & ~sig['nominal']
sig['nominal_only'] = sig['nominal'] & ~sig['decomp']
sig['all days'] = pd.Series(True, cal)

def events(m, h):
    out, last = [], -10 ** 9
    for i in np.flatnonzero(m.values):
        if i + 1 + h < len(cal) and i - last >= h: out.append(i); last = i
    return out

def fmt(v):
    if not len(v): return 'n 0'
    top = v.nlargest(max(1, len(v) // 10))
    return (f"n {len(v):4d} med {v.median() * 100:+5.2f} win {(v > 0).mean():4.0%} sum {v.sum() * 100:+7.1f} "
            f"top10% {top.sum() * 100:+6.1f} ex-top {(v.sum() - top.sum()) * 100:+7.1f}")
out = []
for h in (5, 10, 21):
    out.append(f"\n== hold {h} sessions (log returns, %); 'xd' = dollar-hedged GLD (minus beta x dollar over the hold)")
    for nm, m in sig.items():
        ev = events(m.fillna(False), h)
        if not ev: out.append(f"{nm:13s} no events"); continue
        i0, i1 = np.array(ev) + 1, np.array(ev) + 1 + h
        lg = np.log(g)
        r = pd.Series(lg.values[i1] - lg.values[i0], cal[i0])
        du = pd.Series(np.log(F.DTWEXBGS.values[i1] / F.DTWEXBGS.values[i0]), cal[i0])
        xd = r - beta.values[i0] * du
        dpre = pd.Series(ch.DTWEXBGS.values[ev] / F.DTWEXBGS.values[np.array(ev) - 5], cal[i0])
        for per, a, b in (('pre', '2006', '2019'), ('IS', '2020', '2023'), ('OOS', '2024', '2026')):
            rr, xx = r[a:b], xd[a:b]
            if nm == 'all days' and per != 'IS' and h != 10: continue
            out.append(f"{nm:13s} {per:3s} raw {fmt(rr)} | xd med {xx.median() * 100:+5.2f} sum {xx.sum() * 100:+6.1f}"
                       + (f" | $ fell before: med {rr[dpre[a:b] < 0].median() * 100:+5.2f} (n{(dpre[a:b] < 0).sum()}), rose: med {rr[dpre[a:b] >= 0].median() * 100:+5.2f}" if len(rr) else ''))
# regression of 10-session forward GLD on the decomposition, daily (overlapping), HAC-free: just coefficients by period
fwd = np.log(g).shift(-11) - np.log(g).shift(-1)
X = pd.concat({'dreal': ch.DFII10, 'dbe': ch.T10YIE, 'dusd': np.log(F.DTWEXBGS).diff(5)}, axis=1)
out.append("\nOLS 10-session forward GLD (%) on 5-session dReal, dBreakeven (pp), dDollar (log): coef per period (overlapping days, no t-stats)")
for per, a, b in (('pre', '2006', '2019'), ('IS', '2020', '2023'), ('OOS', '2024', '2026')):
    Z = pd.concat([X, fwd.rename('y')], axis=1)[a:b].dropna()
    A = np.c_[np.ones(len(Z)), Z[['dreal', 'dbe', 'dusd']].values]
    c = np.linalg.lstsq(A, Z.y.values * 100, rcond=None)[0]
    out.append(f"  {per:3s} n {len(Z)} const {c[0]:+.3f} dreal {c[1]:+.3f} dbe {c[2]:+.3f} dusd {c[3]:+.2f}")
print('\n'.join(out)); open('engine/reports/gld_real_yield.txt', 'w').write('\n'.join(out) + '\n')
