"""Bull call sleeves on top of "Guarded Stack + Shells" (docs/swing_research.md 2026-12-21: stack + pullback10 sleeve 60%,
cut to half the day after QQQ 5d realized vol > 40%, shell shorts 40% at 20% fee) and on top of the plain stack + sleeve.
Sleeves: the grid's passing rows that hold up on both tickers, alone and as an equal-weight portfolio (several gates at
once). Blend = (1 - w) base + w sleeve, rebalanced daily. Usage: QUOTE=15:50 python -m engine.experiments.bull_call.bull_call_shells"""
from engine.experiments import auditor_scan as A
from engine.experiments.bull_call.bull_call_sleeve import *

df = pd.read_csv('engine/.cache/shell_shorts.csv', dtype={'filed': str}); clean = df[(df.entry_px >= 5) & df.short_5.notna()]
s = A.book(clean, 2015, fee=0.20)[0].pct_change().reindex(sess).fillna(0)
qr = q.pct_change().reindex(sess).fillna(0); vol5 = qr.rolling(5).std() * 252 ** .5
g = np.where((vol5 > .4).shift(1).fillna(False), .5, 1.); guarded = .6 * g * base + .4 * s
ROWS = [('SPY', .30, .10, 14, 'tp50', 'EMA50 down'), ('QQQ', .60, .40, 14, 'tp100', 'ATM call IV > put IV'),
        ('SPY', .60, .40, 14, 'tp100', 'ATM call IV > put IV'), ('QQQ', .50, .15, 14, 'hold', 'ATM put IV > call IV'),
        ('SPY', .50, .15, 14, 'hold', 'ATM put IV > call IV'), ('QQQ', .50, .15, 7, 'hold', 'VIX backwardation'),
        ('SPY', .50, .15, 7, 'hold', 'VIX backwardation'), ('QQQ', .40, .20, 30, 'hold', 'no earnings window'),
        ('SPY', .40, .20, 30, 'hold', 'no earnings window')]
MS, GS = {tk: marks(bt.t[tk]) for tk in ('QQQ', 'SPY')}, {tk: gates(tk) for tk in ('QQQ', 'SPY')}
SL = {f"{tk} {ld:.2f}/{sd:.2f} {dte}d {ex} | {gt}": sleeve_returns(tk, ld, sd, dte, ex, gt, .1, MS[tk], GS[tk])
      for tk, ld, sd, dte, ex, gt in ROWS}
SL['portfolio of all 9 (equal weight)'] = pd.concat(SL.values(), axis=1).mean(axis=1)
for bn, bs in (('stack + sleeve', base), ('Guarded Stack + Shells', guarded)):
    print(f"\n{bn:70s} {st(eq(bs))}")
    for lbl, x in SL.items():
        print(f"{lbl + ' f10%':70s} {st(eq(x))}  corr {x.corr(bs):+.2f}")
        for w in (.05, .1, .2, .3):
            print(f"{'  blend w' + f'{w:.0%}':70s} {st(eq((1 - w) * bs + w * x))}", flush=True)
# upper bound: in-sample max-Sharpe (tangency) mix of the base and all 9 sleeves, any weights incl. short (look-ahead on purpose)
X = pd.concat([base, guarded, *list(SL.values())[:-1]], axis=1).values
for bn, cols in (('stack + sleeve', [0]), ('Guarded Stack + Shells', [1])):
    Y = X[:, cols + list(range(2, X.shape[1]))]; mu = Y.mean(0); w = np.linalg.solve(np.cov(Y.T), mu)
    print(f"tangency on {bn}: Sharpe {(mu @ w) ** .5 * 252 ** .5:.2f}, weights " + ' '.join(f"{v / w.sum():+.0%}" for v in w))
