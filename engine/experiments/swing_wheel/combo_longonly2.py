"""Long-only combo, round 2 (goal 2026-12-25; round 1 = combo_longonly_regime.py: per-regime weight grids overfit, none beat
the vol5 > 35% guard alone OOS). Streams as excess over bills: G = guarded stack + pullback10 swing sleeve (stack 50% when
QQQ 5d vol > 35% on the prior close), P = shares on every swing entry incl. 3%-day trades (f 10% per trade, as in
bull_call_sizing), rsi2, cef long cheapest quintile. No shells (shorting). Static weights (sum 1, 0.05 grid) fit on IS
(2020-23) excess Sharpe; dynamic = the IS-best mix vol-targeted on its own 20d realized vol (cap 1.5x, floor 0.25x), target
= its IS vol, 0.2% per unit of exposure change. Leverage rows borrow at bills + 0.5%.
Usage: QUOTE=15:50 TK=QQQ THREADS=1 python -u -m engine.experiments.swing_wheel.combo_longonly2"""
import itertools
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.bull_call.bull_call_swing2 import T, base, vol5, sess
from engine.experiments.bull_call.bull_call_ivr import shares, book

X = pd.read_parquet('engine/.cache/combo_all_X.parquet')
ix = sess[(sess >= X.index[0]) & (sess <= X.index[-1])]
tb = data.fred('DTB3'); tb.index = pd.to_datetime(tb.index)
bill = tb.sort_index().shift().reindex(ix, method='ffill') / 100 / 252   # 3-month bill, prior day (BIL's raw close drops its payouts: ~0%/yr)
g = pd.Series(np.where((vol5 > .35).shift(1).fillna(False), .5, 1.), sess)
P = book({i: shares(r) for i, r in zip(T.index, T.itertuples())}, list(T.index))[1]
S = pd.DataFrame({'G': (g * base).reindex(ix) - g.reindex(ix) * bill, 'P': P.reindex(ix).fillna(0),
                  'rsi2': X.rsi2.reindex(ix).fillna(0), 'cef': X['cef long cheap q'].reindex(ix).fillna(0)})
IS = ix < pd.Timestamp('2024-01-01')
sh = lambda x: x.mean() / x.std() * 252 ** .5
cagr = lambda x: (1 + x).prod() ** (252 / len(x)) - 1
mdd = lambda x: ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min()


def row(lbl, e):
    x = e + bill
    print(f"{lbl:40s} full {cagr(x):6.1%} {sh(e):5.2f} {mdd(x):6.1%} | IS {cagr(x[IS]):6.1%} {sh(e[IS]):5.2f} {mdd(x[IS]):6.1%} | "
          f"OOS {cagr(x[~IS]):6.1%} {sh(e[~IS]):5.2f} {mdd(x[~IS]):6.1%} | ex top10 {sh(e.drop(e.nlargest(10).index)):5.2f} | "
          + ' '.join(f"{y}:{sh(e[e.index.year == y]):.1f}" for y in sorted(set(e.index.year))), flush=True)


print("IS corr:\n", S[IS].corr().round(2))
for c in S: row(c, S[c])
W = np.array([w for w in itertools.product(range(21), repeat=4) if sum(w) == 20], float) / 20
sc = [sh(S[IS] @ w) for w in W]
for j in np.argsort(sc)[::-1][:5]: row('static ' + ' '.join(f"{c}{w:.2f}" for c, w in zip(S, W[j]) if w), S @ W[j])
for m in (1, 2, 3):                                                 # the bull_call_sizing frame: G 90% + m x P 10%
    row(f'G .9 + P .1 x{m}', .9 * S.G + .1 * m * S.P)
x = S @ W[int(np.argmax(sc))]
vt = (x[IS].std() / x.rolling(20).std()).shift(1).clip(.25, 1.5).fillna(1)
d = vt * x - .002 * vt.diff().abs().fillna(0)
row('IS-best, vol-targeted', d)
for L in (1.5, 2, 2.5):
    row(f'  x{L} leverage', L * x - (L - 1) * .005 / 252); row(f'  vol-targeted x{L}', L * d - (L - 1) * .005 / 252)
