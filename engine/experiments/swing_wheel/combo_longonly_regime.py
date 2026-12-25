"""Best long-only combo with regime-dependent weights (goal 2026-12-25: "best combo of all our positive techniques, best CAGR
and Sharpe without shorting, options allowed, dynamic allocation by market condition"). No short stock, no short sleeves:
shell shorts, short QQQ, atm short, CEF / ETF-residual long-short, ETF trend (long or short) and FX carry are out.
Streams (daily total returns): stack = live stack A+3D take 4x wait (sells options, allowed); swing = pullback10 swing sleeve
in shares incl. 3%-day trades (5 slots, funded from the stack while open, 30%); rsi2 = RSI(2) ETF dip-buy; cef = CEF long
cheapest quintile; QQQ, TLT, GLD buy and hold; bills = BIL. combo_all_X streams are excess over bills, BIL added back.
Regimes on the prior close: QQQ above / below its 200d average x QQQ 20d vol above / below its IS median. Weights on a 0.1
simplex grid per regime, fit on IS (2020-23) excess-of-bills Sharpe by coordinate ascent over regimes, OOS 2024+ read once; 0.2% cost per
unit of weight moved at a regime switch. Compared with the best static mix and the existing vol5 > 35% guard.
Usage: QUOTE=15:50 TK=QQQ THREADS=1 python -u -m engine.experiments.swing_wheel.combo_longonly_regime"""
import itertools
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.bull_call.bull_call_sleeve import sr, sess, T, sleeve

T3 = pd.read_csv('engine/.cache/swing_entry3.csv', parse_dates=['d_in', 'd_out'])
g = pd.concat([T[T.entry == 'pullback10'], T3[(T3.entry == 'pullback10') & (T3.d_in >= '2020-01-01')]]).sort_values('d_in')
R, N = sleeve(g, 5)
X = pd.read_parquet('engine/.cache/combo_all_X.parquet')
ix = sess[(sess >= X.index[0]) & (sess <= X.index[-1])]
px = {k: data.bars(k).close.astype(float) for k in ('QQQ', 'TLT', 'GLD', 'BIL')}
ret = {k: v.pct_change().reindex(ix).fillna(0) for k, v in px.items()}
bill = ret.pop('BIL')
S = pd.DataFrame({'stack+swing': ((1 - .3 * N) * sr + .3 * R).reindex(ix).fillna(0),
                  'rsi2': X.rsi2.reindex(ix).fillna(0) + bill, 'cef': X['cef long cheap q'].reindex(ix).fillna(0) + bill,
                  **ret, 'bills': bill})
IS = ix < pd.Timestamp('2024-01-01')
q = px['QQQ']
up = (q > q.rolling(200).mean()).shift(1).reindex(ix).fillna(True)
v20 = (q.pct_change().rolling(20).std() * 252 ** .5).shift(1).reindex(ix).bfill()
hv = v20 > v20[IS].median()
REG = {'trend x vol': up.astype(int) * 2 + hv.astype(int), 'trend': up.astype(int), 'vol': hv.astype(int)}
sh = lambda x: x.mean() / x.std() * 252 ** .5 if x.std() > 0 else 0
cagr = lambda x: (1 + x).prod() ** (252 / max(len(x), 1)) - 1
mdd = lambda x: ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min()
K = S.shape[1]
W = np.array([w for w in itertools.product(range(11), repeat=K) if sum(w) == 10], float) / 10
A = S.sub(bill, axis=0).values                                  # excess over bills: fit and Sharpe on excess


def path(Wr, reg):
    w = Wr[reg.values]                                            # daily weights by regime
    cost = .002 * np.abs(np.diff(w, axis=0, prepend=w[:1])).sum(1)
    return pd.Series((A * w).sum(1) - cost, ix)


def fit(reg, n=None):
    n = n or reg.max() + 1
    Wr = np.tile(W[np.argmax([sh(pd.Series(A[IS] @ w)) for w in W])], (n, 1))   # start from the best static mix
    for _ in range(3):
        for k in range(n):
            best = -9
            for w in W:
                Wr[k] = w; s = sh(path(Wr, reg)[IS])
                if s > best: best, bw = s, w.copy()
            Wr[k] = bw
    return Wr


def row(lbl, e):                                                  # e = excess returns; CAGR / DD on e + bills
    x = e + bill; top = e.drop(e.nlargest(10).index)
    print(f"{lbl:34s} full {cagr(x):6.1%} {sh(e):5.2f} {mdd(x):6.1%} | IS {cagr(x[IS]):6.1%} {sh(e[IS]):5.2f} {mdd(x[IS]):6.1%} | "
          f"OOS {cagr(x[~IS]):6.1%} {sh(e[~IS]):5.2f} {mdd(x[~IS]):6.1%} | ex top10 days {sh(top):5.2f} | "
          + ' '.join(f"{y}:{sh(e[e.index.year == y]):.1f}" for y in sorted(set(x.index.year))), flush=True)


print("streams (corr to stack+swing IS):")
for c in S: row(f"  {c} ({S[c][IS].corr(S['stack+swing'][IS]):+.2f})", S[c] - bill)
gd = np.where((S.QQQ.rolling(5).std() * 252 ** .5 > .35).shift(1).fillna(False), .5, 1.)
row('stack+swing, vol5>35% guard', gd * (S['stack+swing'] - bill))
ws = W[np.argmax([sh(pd.Series(A[IS] @ w)) for w in W])]
print('static IS-best:', dict(zip(S.columns, ws))); row('static IS-best', pd.Series(A @ ws, ix))
for name, reg in REG.items():
    Wr = fit(reg); x = path(Wr, reg)
    print(f"\n{name}: regime share of days {np.bincount(reg.values) / len(reg)}")
    for k in range(len(Wr)): print(f"  regime {k}: {dict((c, w) for c, w in zip(S.columns, Wr[k]) if w)}")
    row(f'dynamic {name}', x)
    for L in (1.25, 1.5):                                         # margin on the whole mix (borrow at bills + 0.5%)
        row(f'  x{L} leverage', L * x - (L - 1) * .005 / 252)
