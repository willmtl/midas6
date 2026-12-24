# Stock-and-cash benchmark for the whole options book (list 8 #2). Live stack 'A+3D take 4x, wait': every open option leg
# (wheel short puts, A, D, H; stack_ns.pkl from stack_orders_dump.py, qty in contracts) gets its dollar delta at each
# session's 15:50 mid implied vol (stale quote: last good IV of the same leg). Held wheel shares + covered call are not in
# the dump: their delta is the held-days beta of the wheel sleeve on QQQ x equity (fitted on the whole sample, so the
# benchmark is if anything flattered). Benchmark day t = (dollar delta at t-1 / equity) x QQQ return + rest in T-bills
# (borrowed at the same rate above 1x) - 1 bp on the QQQ notional traded to rebalance. Swing sleeve left out of both.
# Compared with the stack's daily return (ttt_stack_legs tot): CAGR / Sharpe / maxDD, worst weeks, QQQ-worst weeks.
# Output: engine/reports/stack_delta_benchmark.txt
import pickle, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol, bs_delta
Z = pickle.load(open('engine/.cache/studies/stack_ns.pkl', 'rb'))   # own cache written by stack_orders_dump.py
S, e, sess, Q = Z['S'], Z['e'], Z['sess'], Z['Q']
rate = Z['rate'].reindex(sess).ffill().fillna(0)
L = pd.read_parquet('engine/.cache/studies/ttt_stack_legs.parquet').reindex(sess)
tot, held = L['tot'].fillna(0), L['held'].fillna(0).astype(bool)
q_ret = D.bars('QQQ', start='2019-01-01').adj_close.pct_change().reindex(sess).fillna(0)
legs = Z['legs']   # includes the wheel short puts (sleeve 'wheel')
rows = []
for sl, r, K, X, q, a, b in legs:
    for d in sess[(sess >= a) & (sess < b)]: rows.append((sl, d, r, float(K), pd.Timestamp(X), float(q)))
R = pd.DataFrame(rows, columns=['sl', 'd', 'right', 'K', 'X', 'q'])
ba = [Q.get((d, r, K, X)) for d, r, K, X in zip(R.d, R.right, R.K, R.X)]
R['mid'] = [np.nan if v is None else (v[0] + v[1]) / 2 for v in ba]
R['s'] = S.reindex(R.d).to_numpy()
R['T'] = ((R.X - R.d).dt.days + 0.3) / 365
R['iv'] = implied_vol(R.mid, R.s, R.K, R['T'], R.right.to_numpy())
miss = R.iv.isna().mean()
k = ['sl', 'right', 'K', 'X']
R = R.sort_values(k + ['d'])
R['iv'] = R.groupby(k).iv.transform(lambda x: x.ffill().bfill()).fillna(R.iv.median())
R['dd'] = R.q * 100 * R.s * bs_delta(R.s, R.K, R['T'], R.iv, R.right.to_numpy())
DD = R.pivot_table(index='d', columns='sl', values='dd', aggfunc='sum').reindex(sess).fillna(0)
hb = np.polyfit(q_ret[held], L['wheel'].fillna(0)[held], 1)[0]
DD['shares'] = np.where(held, hb * e, 0.0)
book = DD.sum(axis=1)
lev = (book / e).shift(1).fillna(0)
cost = (book.diff().abs() / e).shift(1).fillna(0) * 1e-4
bench = lev * q_ret + (1 - lev) * rate / 252 - cost
def st(r):
    g = (1 + r).cumprod(); y = len(r) / 252
    return f"CAGR {(g.iloc[-1] ** (1 / y) - 1) * 100:6.2f} Sharpe {r.mean() / r.std() * 252 ** .5:5.2f} maxDD {(g / g.cummax() - 1).min() * 100:6.2f}"
out = [f'leg-sessions {len(R)}, no usable quote {miss:.1%} (last good IV carried); held-days wheel beta on QQQ {hb:.2f}',
       'avg delta / equity by sleeve: ' + ' '.join(f'{c} {(DD[c] / e).mean():+.2f}' for c in DD.columns) +
       f' | book {lev.mean():+.2f} (median {lev.median():+.2f}, 5th..95th {lev.quantile(.05):+.2f}..{lev.quantile(.95):+.2f})',
       f'rebalance cost total {cost.sum() * 100:.2f} pt']
for nm, a, b in (('full', None, None), ('IS 2020-23', None, '2023'), ('OOS 2024+', '2024', None)):
    s_, b_ = tot[a:b], bench[a:b]; x = s_ - b_; top = x.nlargest(max(1, len(x) // 20)).sum()
    out.append(f'{nm:11s} stack     {st(s_)}\n{"":11s} benchmark {st(b_)}\n{"":11s} QQQ       {st(q_ret[a:b])}\n{"":11s} '
               f'excess sum {x.sum() * 100:+7.2f} pt, median day {x.median() * 1e4:+.2f} bp, top 5% days {top * 100:+.2f} pt, '
               f'ex-top 5% {(x.sum() - top) * 100:+.2f} pt, worst 5% days {x.nsmallest(max(1, len(x) // 20)).sum() * 100:+.2f} pt')
W = pd.DataFrame({'stack': tot, 'bench': bench, 'qqq': q_ret}).resample('W-FRI').apply(lambda x: (1 + x).prod() - 1)
out.append('\nworst 10 QQQ weeks (%): stack / benchmark / QQQ')
for d, x in W.nsmallest(10, 'qqq').iterrows(): out.append(f'  {d.date()} {x.stack * 100:+6.2f} {x.bench * 100:+6.2f} {x.qqq * 100:+6.2f}')
for c in ('stack', 'bench'):
    v = W[c] * 100
    out.append(f'{c:5s} worst week {v.min():+.2f}, 5th pct week {v.quantile(.05):+.2f}, avg of own 10 worst {v.nsmallest(10).mean():+.2f}; '
               f'sum on 20 worst QQQ weeks {W.nsmallest(20, "qqq")[c].sum() * 100:+.2f}; sum on 20 best QQQ weeks {W.nlargest(20, "qqq")[c].sum() * 100:+.2f}')
ex = tot - bench
out.append('\nexcess by year (pt): ' + ' '.join(f'{y}:{v * 100:+.1f}' for y, v in ex.groupby(ex.index.year).sum().items()))
print('\n'.join(out)); open('engine/reports/stack_delta_benchmark.txt', 'w').write('\n'.join(out) + '\n')
