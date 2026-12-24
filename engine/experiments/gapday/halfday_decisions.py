# Wheel-stack decisions on early-close (13:00) days, as a trading decision (ttt_67_short_sessions.md checked IV and strike
# choice only). Every option order the live stack ('A+3D take 4x, wait', stack_orders.parquet) places on a half day is
# priced three ways on the same contract: (1) backtest = the cached 15:50 quote it was simulated with (after the 13:00
# close on a half day), (2) early = executable at 12:45, 15 minutes before the real close (sell at the bid, buy at the
# ask), (3) next = wait for the next session's 15:50 (same contract). The early-vs-next difference carries the theta over
# the holiday break (idle collateral) and the move over the break (exposure). Cash in % of equity, + = better for the stack.
# Fetch (serial ThetaData): `timeout 3h env THREADS=1 python -m engine.experiments.gapday.halfday_decisions fetch`
# Output: engine/reports/halfday_decisions.txt
import sys, pickle, numpy as np, pandas as pd
import engine.data as D
NY = 'America/New_York'
Z = pickle.load(open('engine/.cache/studies/stack_ns.pkl', 'rb'))   # own cache from stack_orders_dump.py
sess, E, Q = Z['sess'], Z['e'], Z['Q']
HD = pd.to_datetime(['2020-11-27', '2020-12-24', '2021-11-26', '2022-11-25', '2023-07-03', '2023-11-24', '2024-07-03', '2024-11-29',
                     '2024-12-24', '2025-07-03', '2025-11-28', '2025-12-24', '2026-11-27'])   # XNYS early closes (ttt_67)
O = pd.read_parquet('engine/.cache/studies/stack_orders.parquet'); O['d'] = pd.to_datetime(O.d); O['X'] = pd.to_datetime(O.X)
O = O[O.d.isin(HD)].copy(); nxt = dict(zip(sess[:-1], sess[1:])); O['nd'] = O.d.map(nxt)
def quote(d, X, r, K, hm):
    q = D.chain_5m('QQQ', str(d.date()), str(pd.Timestamp(X).date()))
    if q is None or not len(q): return None
    q = q[(q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta(hm)) & (q.right == r) & (q.strike == K)]
    return (float(q.bid.iloc[0]), float(q.ask.iloc[0])) if len(q) else None
if __name__ == '__main__' and sys.argv[1:] == ['fetch']:
    for d, X in set(zip(O.d, O.X)) | set(zip(O.nd, O.X)):
        if X >= d: D.chain_5m('QQQ', str(d.date()), str(pd.Timestamp(X).date())); print(d.date(), X.date(), flush=True)
    print('done'); sys.exit()
rows = []
for x in O.itertuples():
    px = lambda q: np.nan if q is None or not q[1] > 0 else (q[0] if x.side < 0 else q[1])   # sell at the bid, buy at the ask
    bt = px(Q.get((x.d, x.right, x.K, x.X)))
    early = px(quote(x.d, x.X, x.right, x.K, '12h45min'))
    nx = px(quote(x.nd, x.X, x.right, x.K, '15h50min')) if x.X > x.nd else np.nan
    cash = lambda p: -x.side * x.n * 100 * p / E[x.d] * 100   # pt of equity; sells (side -1) bring cash in
    rows.append(dict(d=x.d, sleeve=x.sleeve, kind=x.kind, right=x.right, K=x.K, X=x.X, side=x.side, bt=cash(bt), early=cash(early), next=cash(nx)))
R = pd.DataFrame(rows)
s = D.bars('QQQ').close
out = [f'half days with stack orders: {R.d.nunique()} of {len(HD)}; orders {len(R)} (by sleeve {R.sleeve.value_counts().to_dict()})',
       'cash per order, pt of equity (+ = better). bt = simulated 15:50 quote (after the 13:00 close); early = 12:45 executable; next = next session 15:50 executable']
out.append(f"\n{'day':10s} {'sleeve':6s} {'kind':5s} {'leg':14s} {'side':>4s} {'bt':>7s} {'early':>7s} {'next':>7s} {'early-next':>10s}")
for x in R.sort_values(['d', 'sleeve']).itertuples():
    out.append(f"{x.d.date()} {x.sleeve:6s} {x.kind:5s} {x.right}{x.K:.0f} {x.X.date()} {x.side:+4d} {x.bt:+7.3f} {x.early:+7.3f} {x.next:+7.3f} {x.early - x.next:+10.3f}")
out.append('\nper half day (sum over its orders), early - next and early - bt, pt of equity; QQQ close-to-next-close move')
for d, g in R.groupby('d'):
    out.append(f"  {d.date()} orders {len(g):2d} early-next {(g.early - g.next).sum():+.3f} (n {int((g.early - g.next).notna().sum())}) | early-bt {(g.early - g.bt).sum():+.3f} | "
               f"QQQ {s[nxt[d]] / s[d] - 1:+.2%}")
for c, lab in (('next', 'early - next'), ('bt', 'early - backtest')):
    v = (R.early - R[c]).dropna(); bd = (R.early - R[c]).groupby(R.d).sum()
    out.append(f"{lab}: orders {len(v)}, sum {v.sum():+.3f} pt, median {v.median():+.4f}, days better {(bd > 0).sum()} of {len(bd)}, worst day {bd.min():+.3f}, best {bd.max():+.3f}")
for sl, g in R.groupby('sleeve'):
    v = (g.early - g.next).dropna(); out.append(f"  {sl:6s} early-next sum {v.sum():+.3f} n {len(v)}")
print('\n'.join(out)); open('engine/reports/halfday_decisions.txt', 'w').write('\n'.join(out) + '\n')
