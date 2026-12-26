"""Long-only combo, round 3 (goal 2026-12-25; rounds 1-2 = combo_longonly_regime.py, combo_longonly2.py). Every positive long-only
technique we have, as excess-over-bills daily streams:
  G   guarded stack + pullback10 swing sleeve (live stack incl. weekly double calendar; stack 50% when QQQ 5d vol > 35%)
  P   shares on every swing entry (4% rule + 3%-day trades, pullback10), 10% per trade, now through 2026-11 (round 2 stopped
      2025-11 with the option chains)
  bcs bull call spread on the same entries (30d, long delta 0.85, short delta 0.2, to expiry; bull_call_sizing), to 2025-11
  rsi2 RSI(2) ETF dip-buy; cef CEF long cheapest quintile
  bb  big buyback authorization (>= 5% of cap, cap >= $1B): buy the next session's open, sell its close, long only (the
      SPY hedge of buyback_authsize_overlay added back), 10 bp round trip; daily = mean of that day's trades
  nb  QQQ noise-band intraday momentum, long side only, hourly, 0.3 bp a side, skip the day after a big move (IS q80)
Weights: risky weights sum to 1 (0.1 grid), fit on IS (2020-23) excess Sharpe; then per market condition (prior close):
QQQ vs 200d average, QQQ 20d vol vs IS median, QQQ >= 10% below its 252d high, QQQ 5d return < -3%. Per regime: either new
weights (vectorized coordinate ascent) or one exposure scale (0.5 .. 1.5) on the static mix. 0.2% per unit of weight moved.
Usage: QUOTE=15:50 TK=QQQ THREADS=1 python -u -m engine.experiments.swing_wheel.combo_longonly3"""
import itertools
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.bull_call.bull_call_swing2 import T as T2, base, vol5, sess, run as bc_run
from engine.experiments.swing_wheel.swing_sleeve import T
from engine.experiments.noise_band_perfect import frame, run as nb_run
from engine.experiments.vwap_fade import bars1

X = pd.read_parquet('engine/.cache/combo_all_X.parquet')
ix = sess[sess >= X.index[0]]
tb = data.fred('DTB3'); tb.index = pd.to_datetime(tb.index)
bill = tb.sort_index().shift().reindex(ix, method='ffill') / 100 / 252   # 3-month bill, prior day (BIL's raw close drops its payouts: ~0%/yr)
g = pd.Series(np.where((vol5 > .35).shift(1).fillna(False), .5, 1.), sess)

T3 = pd.read_csv('engine/.cache/swing_entry3.csv', parse_dates=['d_in', 'd_out'])
TT = pd.concat([T[T.entry == 'pullback10'], T3[T3.entry == 'pullback10']]).query("d_in >= '2020-01-01'")
P = pd.Series(0., sess)
for r in TT.itertuples():
    p = np.r_[1., np.array(r.path.split(), float)]; d = sess[sess >= r.d_in][:len(p)]
    P = P.add(.1 * pd.Series(p[:len(d)], d).diff().fillna(0), fill_value=0)
nP = pd.Series(0., sess)
for r in TT.itertuples(): nP[(sess >= r.d_in) & (sess <= r.d_out)] += 1
bcs = list(bc_run(T2, {'b': (30, .85, .2, 'expiry', True)}).values())[0][1]

E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc'])
spy = data.bars('SPY'); spy.index = pd.to_datetime(spy.index).normalize()
E['td'] = sess[np.minimum(sess.searchsorted(E.filed) + 1, len(sess) - 1)]
E['raw'] = E.oc + (spy.close / spy.open - 1).reindex(E.td).values
bb = (E.raw - .001).groupby(E.td).mean()

nb = nb_run(frame(bars1('QQQ')), freq=60, side='long', cost=.3e-4); nb.index = pd.to_datetime(nb.index)
c = data.bars('QQQ').close.astype(float); c.index = pd.to_datetime(c.index).normalize()
z = (np.log(c).diff().abs() / np.log(c).diff().rolling(60).std()).shift().reindex(nb.index)
nb = nb.where(~(z > z[:'2023'].quantile(.8)), 0)

S = pd.DataFrame({'G': (g * base).reindex(ix) - g.reindex(ix) * bill, 'P': P.reindex(ix), 'bcs': bcs.reindex(ix),
                  'rsi2': X.rsi2.reindex(ix), 'cef': X['cef long cheap q'].reindex(ix), 'bb': bb.reindex(ix),
                  'nb': nb.reindex(ix)}).fillna(0)
S.assign(bill=bill).to_parquet('engine/.cache/combo_longonly3_S.parquet')   # read by combo58_shares_entry.py, btc_mix58.py
IS = ix < pd.Timestamp('2024-01-01')
q = c.reindex(ix)
REG = {'trend': (q > c.rolling(200).mean().reindex(ix)),
       'vol': (lambda v: v > v[IS].median())(c.pct_change().rolling(20).std().reindex(ix)),
       'QQQ 10% off high': q < .9 * c.rolling(252).max().reindex(ix),
       'QQQ 5d < -3%': c.pct_change(5).reindex(ix) < -.03}
REG = {k: v.shift(1).fillna(False).astype(int) for k, v in REG.items()}
sh = lambda x: x.mean() / x.std() * 252 ** .5 if x.std() > 0 else 0
cagr = lambda x: (1 + x).prod() ** (252 / max(len(x), 1)) - 1
mdd = lambda x: ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min()


def row(lbl, e):
    x = e + bill; top = e.drop(e.nlargest(10).index)
    print(f"{lbl:44s} full {cagr(x):6.1%} {sh(e):5.2f} {mdd(x):6.1%} | IS {cagr(x[IS]):6.1%} {sh(e[IS]):5.2f} {mdd(x[IS]):6.1%} | "
          f"OOS {cagr(x[~IS]):6.1%} {sh(e[~IS]):5.2f} {mdd(x[~IS]):6.1%} | ex top10 {sh(top):5.2f} | "
          + ' '.join(f"{y}:{sh(e[e.index.year == y]):.1f}" for y in sorted(set(e.index.year))), flush=True)


print(f"shares sleeve: max {int(nP.max())} open trades (gross {nP.max() * 10:.0f}%), mean {nP[ix].mean():.1f}")
print("IS corr:\n", S[IS].corr().round(2))
for k in S: row(k, S[k])
A = S.values; K = A.shape[1]
W = np.array([w for w in itertools.product(range(11), repeat=K) if sum(w) == 10], float) / 10


def shs(Y, m):                                                      # Sharpe of each column of Y on rows m
    Y = Y[m]; return Y.mean(0) / Y.std(0) * 252 ** .5


sc = shs(A @ W.T, IS)
for j in np.argsort(sc)[::-1][:3]: row('static ' + ' '.join(f"{c} {w:.1f}" for c, w in zip(S, W[j]) if w), S @ W[j])
ws = W[np.argmax(sc)]; x0 = S @ ws
for L in (1.25, 1.5): row(f'  static x{L} leverage', L * x0 - (L - 1) * .005 / 252)


def cost(wd): return .002 * np.abs(np.diff(wd, axis=0, prepend=wd[:1])).sum(1)


for name, reg in REG.items():
    rv = reg.values; print(f"\n{name}: {rv.mean():.0%} of days in regime 1")
    Wr = np.tile(ws, (2, 1))                                        # new weights per regime, coordinate ascent
    for _ in range(3):
        for k in (0, 1):
            fixed = (A * Wr[rv]).sum(1) * (rv != k)
            Wr[k] = W[np.argmax(shs(fixed[:, None] + (A @ W.T) * (rv == k)[:, None], IS))]
    wd = Wr[rv]; x = pd.Series((A * wd).sum(1) - cost(wd), ix)
    for k in (0, 1): print(f"  regime {k}: " + ' '.join(f"{c} {w:.1f}" for c, w in zip(S, Wr[k]) if w))
    row(f'  {name}: weights per regime', x)
    M = np.array(list(itertools.product(np.arange(.5, 1.51, .25), repeat=2)))  # exposure scale per regime on the static mix
    Y = x0.values[:, None] * M[:, rv].T
    m = M[np.argmax(shs(Y, IS))]; e = m[rv]
    row(f'  {name}: scale {m[0]:.2f} / {m[1]:.2f}', pd.Series(x0.values * e - .002 * np.abs(np.diff(e, prepend=e[0])), ix))
