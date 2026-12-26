"""Buy corporate bonds when credit spreads are wide (2026-12-26; lead from bond_more.md: HYG/LQD cheap tercile +12.9% / +5.9%
fwd 12m OOS, but n 12 months from one crash). Longer history: Moody's Baa and Aaa long corporate yields (FRED BAA, AAA, monthly
averages, 1919+), 10y Treasury GS10 (1953+), 3m bill TB3MS (1934+). Monthly synthetic bond returns from yields (20y par bond:
carry + duration + convexity). Spread = Baa - Aaa (default risk; 1919+).
Signals (month m value, trade from month m+1):
  wide    spread in the top 20% of its trailing 10 years
  widen   6-month spread change in the top 20% of its trailing 10 years
  turn    wide AND spread at least 10% below its 3-month high (peak passed)
Episodes: first month on after 12+ months off. Each episode listed with forward 6/12/24m: Baa minus bills (1934+), Baa minus
Aaa (credit alone), SPY (1993+, total return) and HYG (2007+). Switch: hold Baa while on, else bills; IS 1934-1989, OOS 1990+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/credit_wide.py"""
import sys
import numpy as np, pandas as pd
from engine import data
sys.path.insert(0, 'engine/experiments')
from income_etfs import total_return

M = lambda s: pd.to_numeric(pd.read_csv(f'engine/.cache/fred/{s}.csv', index_col=0, parse_dates=True).iloc[:, 0], errors='coerce').resample('MS').last().dropna()   # FRED csv, curl'd 2026-12-26
baa, aaa, gs10, tb = M('BAA') / 100, M('AAA') / 100, M('GS10') / 100, M('TB3MS') / 100

def bond_ret(y, n=20):                                               # monthly return of a par bond rolled each month
    dy = y.diff(); D = (1 - (1 + y / 2) ** (-2 * n)) / y               # modified duration of a par bond (semiannual)
    C = 2 / y ** 2 * (1 - (1 + y / 2) ** (-2 * n)) - 2 * n / (y * (1 + y / 2) ** (2 * n + 1))
    return (y.shift() / 12 - D.shift() * dy + 0.5 * C.shift() * dy ** 2).dropna()

rB, rA, bill = bond_ret(baa), bond_ret(aaa), (tb.shift() / 12).dropna()
sp = (baa - aaa).dropna()
mtr = lambda tk, st: (lambda t: t.resample('MS').last().pct_change())(total_return(tk, st)[0])
spy, hyg = mtr('SPY', '1993-01-01'), mtr('HYG', '2007-04-01')

tp = lambda s: s.rolling(120, min_periods=60).apply(lambda w: (w[:-1] < w[-1]).mean(), raw=True)
pl, pc = tp(sp), tp(sp.diff(6))
SIG = {'wide': pl >= .8, 'widen': pc >= .8, 'turn': (pl >= .8) & (sp <= .9 * sp.rolling(3).max())}

def fwd(r, d, h):                                                    # compounded return over months d+1 .. d+h
    w = r.loc[d + pd.offsets.MonthBegin(1):d + pd.offsets.MonthBegin(h)]
    return (1 + w).prod() - 1 if len(w) == h else np.nan

def stats(r, b, lab):
    r = r.dropna(); b = b.reindex(r.index); x = r - b
    a = (1 + r).prod() ** (12 / len(r)) - 1; eq = (1 + r).cumprod(); dd = (eq / eq.cummax() - 1).min()
    ex = (1 + np.sort(x.values)[:-6]).prod() ** (12 / len(x)) - 1
    return f'    {lab:22s} CAGR {a*100:5.2f} Sharpe(xs) {x.mean()/x.std()*12**.5:5.2f} maxDD {dd*100:6.1f} excess CAGR ex-6-best {ex*100:5.2f}'

f = lambda v: f'{v*100:+6.1f}' if pd.notna(v) else '     .'
print(f'Now ({sp.index[-1]:%Y-%m}): Baa-Aaa {sp.iloc[-1]*100:.2f}pp, pct vs trailing 10y {pl.iloc[-1]*100:.0f}; '
      f'wide trigger (80th pct of last 10y) {sp.iloc[-121:-1].quantile(.8)*100:.2f}pp; 6m change pct {pc.iloc[-1]*100:.0f}')
for name, on in SIG.items():
    on = on.fillna(False)
    ep = [d for d in on.index if on[d] and not on.loc[:d].iloc[-13:-1].any()]
    print(f'\n== {name}: {len(ep)} episodes, on {on.mean()*100:.0f}% of months')
    print('  start     spread | Baa-bills 6m 12m 24m | Baa-Aaa 12m 24m | SPY 12m 24m | HYG 12m 24m')
    rows = []
    for d in ep:
        xb = {h: fwd(rB, d, h) - fwd(bill, d, h) for h in (6, 12, 24)}
        xa = {h: fwd(rB, d, h) - fwd(rA, d, h) for h in (12, 24)}
        rows.append((d, xb[12], xa[12], fwd(spy, d, 12)))
        print(f'  {d:%Y-%m}   {sp[d]*100:4.2f}  | {f(xb[6])} {f(xb[12])} {f(xb[24])} | {f(xa[12])} {f(xa[24])} | '
              f'{f(fwd(spy, d, 12))} {f(fwd(spy, d, 24))} | {f(fwd(hyg, d, 12))} {f(fwd(hyg, d, 24))}')
    t = pd.DataFrame(rows, columns=['d', 'xb', 'xa', 'spy']).set_index('d')
    for lab, per in (('IS <1990', t.index < '1990'), ('OOS 1990+', t.index >= '1990')):
        u = t[per].xb.dropna()
        if len(u): print(f'  {lab}: Baa-bills 12m median {u.median()*100:+.1f}, win {(u>0).mean()*100:.0f}%, n {len(u)}, '
                         f'worst {u.min()*100:+.1f}, without best {np.sort(u.values)[:-1].mean()*100:+.1f} mean')
    g = on.shift(1).reindex(rB.index).fillna(False)
    sw = rB.where(g, bill)
    for lab, per in (('IS 1934-89', slice('1934', '1989')), ('OOS 1990+', slice('1990', None))):
        print(f'  switch {lab}:'); print(stats(rB.loc[per], bill, 'always Baa')); print(stats(sw.loc[per], bill, f'{name} switch'))

print('\nCheck: synthetic Baa vs LQD monthly total return corr',
      round(pd.concat([rB, mtr('LQD', '2003-01-01')], axis=1).dropna().corr().iloc[0, 1], 2),
      '| vs HYG', round(pd.concat([rB, hyg], axis=1).dropna().corr().iloc[0, 1], 2))
