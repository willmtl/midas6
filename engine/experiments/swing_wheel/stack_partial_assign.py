# Partial early assignment of deep-ITM wheel puts across the one cash account (list 8 #7; prior single-put test:
# wheel_ideas_batch8b.py 'early'). Live stack 'A+3D take 4x, wait' (stack_ns.pkl, our own dump from stack_orders_dump.py).
# Flag = a wheel short put whose 15:50 mid - intrinsic <= carry on the strike to expiry (K r T) + slack x spot: exercising
# early is rational for the holder (QQQ dividends ignored). On the first flagged session, assume fraction f of the
# contracts is assigned overnight (shares at K next morning). Policies for the assigned shares, scored per share from the
# flag to the put's actual close (roll/expiry) in the dump, against holding the put (baseline -mid at close):
#   keep    : hold the shares (cash account: the put was cash-secured, so the strike cash is already reserved) -> S_c - K
#   sell    : sell them at the next session's 15:50 price less 1 bp -> S_next - K (exposure gone until the put's close)
# Cash side: shares cost exactly the reserved strike, so the only new cash is the A sleeve's put-spread debit on held
# days and free collateral is unchanged; forced sales / missed swing entries come from stack_collateral_priority.
# Output: engine/reports/stack_partial_assign.txt
import pickle, numpy as np, pandas as pd
Z = pickle.load(open('engine/.cache/studies/stack_ns.pkl', 'rb'))   # own cache written by stack_orders_dump.py
S, e, sess, Q = Z['S'], Z['e'], Z['sess'], Z['Q']
rate = Z['rate'].reindex(sess).ffill().fillna(0)
nxt = pd.Series(sess[1:].append(pd.DatetimeIndex([sess[-1]])), index=sess)
rows = []
for f0, K, prem, X, c, n in Z['WP']:
    f0, X, c, K = pd.Timestamp(f0), pd.Timestamp(X), pd.Timestamp(c), float(K)
    life = sess[(sess > f0) & (sess <= min(c, X))]
    for d in life:
        q = Q.get((d, 'P', K, X))
        if q is None or not S[d] < K: continue
        mid, T = (q[0] + q[1]) / 2, (X - d).days / 365
        tv = mid - (K - S[d])
        if tv <= K * rate[d] * T + 0.001 * S[d]:
            qc = [Q.get((x, 'P', K, X)) for x in life[life <= c][::-1]]
            qc = next((v for v in qc if v is not None), None)
            mc = (qc[0] + qc[1]) / 2 if qc is not None else max(K - S.asof(c), 0)
            sc = S.asof(min(c, X))
            rows.append(dict(d=d, K=K, X=X, c=c, n=n, S=S[d], tv=tv, left=len(life[life > d]),
                             itm_c=sc < K, keep=(sc - K) + mc, sell=(S[nxt[d]] * (1 - 1e-4) - K) + mc,
                             notional=n * K / e[d]))
            break
R = pd.DataFrame(rows)
R.to_csv('engine/reports/stack_partial_assign_rows.csv', index=False)
out = [f"{len(Z['WP'])} wheel puts 2020-26, {len(R)} flagged deep-ITM (tv <= K r T + 0.1% spot) at 15:50; "
       f"{R.itm_c.sum()} still ITM at the put's actual close (assigned/rolled anyway)",
       'per flagged put, % of strike notional per assigned share (x f for partial assignment f); vs holding the put to its close']
for _, x in R.iterrows():
    out.append(f"  {x.d.date()} K {x.K:.0f} S {x.S:.2f} exp {x.X.date()} close {x.c.date()} sessions left {x.left} "
               f"tv {x.tv:+.2f} | keep {x.keep / x.K * 100:+.2f}% sell-next {x.sell / x.K * 100:+.2f}% | notional {x.notional:.2f}x equity")
for c in ('keep', 'sell'):
    v = R[c] / R.K * 100
    out.append(f"{c:4s} vs hold put: sum {v.sum():+.2f}% median {v.median():+.2f}% worst {v.min():+.2f}% best {v.max():+.2f}% | "
               f"IS {v[R.d < '2024'].sum():+.2f} (n{(R.d < '2024').sum()}) OOS {v[R.d >= '2024'].sum():+.2f} (n{(R.d >= '2024').sum()}) | "
               f"stack equity impact at f=1: sum {(v / 100 * R.notional).sum() * 100:+.2f}% , f=0.5: {(v / 100 * R.notional).sum() * 50:+.2f}%")
print('\n'.join(out)); open('engine/reports/stack_partial_assign.txt', 'w').write('\n'.join(out) + '\n')
