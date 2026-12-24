"""Order and position dump of the live stack (A+3D take 4x, wait) for stack_hedge_pair.py and stack_netting.py: runs
stack_iter_check.py's build (cached QQQ EOD chains, no fetch) like ttt_stack_legs.py, re-runs A, H and D with their
contracts logged (expiry included), and saves every option order and the open put/call legs of every sleeve to
engine/.cache/studies/stack_orders.parquet (+ stack_ns.pkl: S, e, held, sess, WP, iv inputs).
  deck-stack exec backend -- env PYTHONPATH=/app python -u -W ignore engine/experiments/_run_cached.py engine/experiments/swing_wheel/stack_orders_dump.py"""
import builtins, os, sys, pickle, numpy as np, pandas as pd
_rep = os.replace; os.replace = lambda a, b: None if 'reports' in str(b) else _rep(a, b)
_open, _csv = builtins.open, pd.read_csv
builtins.open = lambda f, m='r', *a, **k: _open('/dev/null' if ('w' in m or 'a' in m) and 'reports' in str(f) else f, m, *a, **k)
pd.read_csv = lambda f, *a, **k: (pd.DataFrame(columns=['d', 'f', 'x', 'kind', 'tot', 'k']).astype({'d': 'datetime64[ns]'})
                                  if 'wheel_intraday_late_rows' in str(f) else _csv(f, *a, **k))
s = _open('engine/experiments/stack_iter_check.py').read()
exec(s[:s.index('W20 = []')])
builtins.open, pd.read_csv, os.replace = _open, _csv, _rep
NM = 'A+3D take 4x, wait'

class _L(list):   # A's path() logs no expiry: take it from the caller's short leg
    def append(self, v): super().append(tuple(v) + (pd.Timestamp(sys._getframe(1).f_locals['sp'].expiration),))
W.LOG = _L()
pA2 = W.path(W.HN, k=kA, legs=legsA, fee=0.65, slip=0.25)[0] - e
logA2 = list(W.LOG)
DL = []
h = _open('engine/experiments/_stack_iter_helpers.py').read()
h = h.replace('LOG.append([d, l.expiration, l.strike, h.strike, n])', 'LOG.append([d, l.expiration, l.strike, h.strike, n, l.expiration, deb])')
h = h.replace('deb = sum(r[s_ + \'mid\'][0] for s_ in \'PC\'); u = 0.01 * e[d] / deb', 'deb = sum(r[s_ + \'mid\'][0] for s_ in \'PC\'); u = 0.01 * e[d] / deb; DL.append((d, r.x, L4, u))')
assert h.count('DL.append') == 1 and h.count('l.expiration, deb]') == 1
exec(h)
pH2, HL = spread(fr=F3, k=4)
D2 = calendar(0.15, 30)
print('check A', float((pA2 - pA).abs().max()), 'D', float((D2 - D0).abs().max()), flush=True)

O = []   # (day, right, K, X, side +1 buy / -1 sell, contracts, sleeve, open/close)
for f, k, prem, x, c, n in WP:
    O.append((f, 'P', k, x, -1, n / 100, 'wheel', 'open'))
    if c < x: O.append((c, 'P', k, x, 1, n / 100, 'wheel', 'close'))
calls = [l for l in log if l[1] == 'sold C']
for l in calls:
    f, k, x = l[0], l[2], pd.Timestamp(l[4]); n = np.floor(e[f] / S[f] / 100)
    nxt = [m[0] for m in log if m[0] > f and m[1] in ('rolled C', 'called away', 'sold')]
    O.append((f, 'C', k, x, -1, n, 'wheel', 'open'))
    if nxt and nxt[0] < x and log[[m[0] for m in log].index(nxt[0])][1] != 'called away': O.append((nxt[0], 'C', k, x, 1, n, 'wheel', 'close'))
for a, b, sk, lk, n, x in logA2:
    O += [(a, 'P', sk, x, -1, n / 100, 'A', 'open')] + ([(a, 'P', lk, x, 1, n / 100, 'A', 'open')] if lk is not None else [])
    if b < x: O += [(b, 'P', sk, x, 1, n / 100, 'A', 'close')] + ([(b, 'P', lk, x, -1, n / 100, 'A', 'close')] if lk is not None else [])
for d, end, k1, k2, n, x, deb in HL:
    O += [(d, 'P', k1, x, 1, n, 'H', 'open'), (d, 'P', k2, x, -1, n, 'H', 'open')]
    if end < x: O += [(end, 'P', k1, x, -1, n, 'H', 'close'), (end, 'P', k2, x, 1, n, 'H', 'close')]
for d, xd, L4, u in DL:
    for side, K, X, n in L4:
        O.append((d, side, K, pd.Timestamp(X), n, 3 * u / 100, 'D', 'open'))
        if pd.Timestamp(X) > xd: O.append((xd, side, K, pd.Timestamp(X), -n, 3 * u / 100, 'D', 'close'))
O = pd.DataFrame(O, columns=['d', 'right', 'K', 'X', 'side', 'n', 'sleeve', 'kind'])
O['d'] = pd.to_datetime(O.d); O['X'] = pd.to_datetime(O.X)
O.to_parquet('engine/.cache/studies/stack_orders.parquet')
print(O.groupby(['sleeve', 'kind']).size().to_string(), flush=True)

# bid/ask of every leg on every session it is open (gap repricing) and on order days (crossing cost)
legs = []   # (sleeve, right, K, X, signed contracts, start, end)
for f, k, prem, x, c, n in WP: legs.append(('wheel', 'P', k, x, -n / 100, f, min(c, x)))
for a, b, sk, lk, n, x in logA2:
    legs.append(('A', 'P', sk, x, -n / 100, a, min(b, x)))
    if lk is not None: legs.append(('A', 'P', lk, x, n / 100, a, min(b, x)))
for d, end, k1, k2, n, x, deb in HL: legs += [('H', 'P', k1, x, n, d, min(end, x)), ('H', 'P', k2, x, -n, d, min(end, x))]
for d, xd, L4, u in DL:
    for side, K, X, n in L4: legs.append(('D', side, K, pd.Timestamp(X), n * 3 * u / 100, d, xd))
Q = {}
need = {(d, r, K, pd.Timestamp(X)) for d, r, K, X in O[['d', 'right', 'K', 'X']].itertuples(index=False)}
for sl, r, K, X, q, a, b in legs:
    for d in sess[(sess >= a) & (sess < b)]: need.add((d, r, K, pd.Timestamp(X)))
for key in need:
    z = t.quote(*key)
    Q[key] = (np.nan, np.nan) if not z else (float(z[0]), float(z[1]))
H2 = pd.DataFrame(HL, columns=['d', 'end', 'k1', 'k2', 'n', 'X', 'deb'])
pickle.dump(dict(S=S, e=e, held=held, sess=sess, WP=WP, legs=legs, Q=Q, HL=H2, logA=logA2, rate=bt.rate.reindex(sess).ffill().fillna(0),
                 G=G[NM] / G[NM].iloc[0], pH=pH2, F3=sorted(F3)), _open('engine/.cache/studies/stack_ns.pkl', 'wb'))
print('saved', len(O), 'orders', len(legs), 'legs', len(Q), 'quotes', flush=True)
