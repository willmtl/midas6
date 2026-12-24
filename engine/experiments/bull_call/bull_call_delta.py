"""Which call delta on the swing entries, fixed or dynamic? (user, 2026-12-24: "have we tried all the delta / did we make the
delta dynamic"). Same trades and exits as bull_call_ivr; one 45d call at delta 0.3 / 0.5 / 0.7 / 0.85 / 0.95 (strike nearest
that Black-Scholes delta at the 15:50 mid IV), each scaled to the shares sleeve's IS daily risk, f 10%, w10%.
Dynamic: per bucket (IV / realized vol terciles, then drawdown-from-high terciles; cuts on IS) pick shares or the delta with the
best IS blend, then read the combined sleeve IS and OOS.
Usage: QUOTE=15:50 TK=QQQ python -m engine.experiments.bull_call.bull_call_delta"""
import numpy as np
import pandas as pd
from engine.experiments.bull_call.bull_call_ivr import call, shares, book, T, row, show, ivrv, sess

DELTAS = (.3, .5, .7, .85, .95)
tr = T.copy(); tr['ir'] = [ivrv(r) for r in tr.itertuples()]
tr = tr[tr.ir.notna()]; ix = list(tr.index); isd = tr.d_in < '2024-01-01'; isx = sess < pd.Timestamp('2024-01-01')
MH = {r.Index: shares(r) for r in tr.itertuples()}
ref = book(MH, ix)[1][isx].std()
C = {'shares': MH}
for dl in DELTAS:
    M = {r.Index: call(r.tk, r.d_in, r.d_out, delta=dl) for r in tr.itertuples()}
    k = ref / book(M, ix)[1][isx].std()
    C[f'call d{dl:.2f}'] = {i: None if m is None else 1 + k * (m - 1) for i, m in M.items()}
    print(f"delta {dl}: risk scale k {k:.2f}")
print("\n1. fixed delta, all trades, calls at the shares' risk"); show([row(n, *book(M, ix)) for n, M in C.items()])


def dyn(name, key):
    q1, q2 = key[isd].quantile([1 / 3, 2 / 3]); b = pd.Series(np.select([key <= q1, key <= q2], ['low', 'mid'], 'high'), index=tr.index)
    rows, pick = [], {}
    for g in ('low', 'mid', 'high'):
        gi = list(tr.index[b == g]); r = {n: row(f"{name} {g}: {n}", *book(M, gi)) for n, M in C.items()}
        rows += list(r.values()); best = max(r, key=lambda n: r[n][10]); pick.update({i: C[best][i] for i in gi})
        print(f"  {name} {g} (cuts {q1:.2f} / {q2:.2f}): IS pick {best}")
    show(rows)
    print(f"\n{name}: dynamic sleeve (IS-picked per bucket) vs all shares")
    show([row('dynamic', *book({i: m for i, m in pick.items() if m is not None} | {i: MH[i] for i in ix if pick.get(i) is None}, ix)),
          row('all shares', *book(MH, ix))])


print("\n2. dynamic by IV / realized vol at entry"); dyn('IV/RV', tr.ir)
print("\n3. dynamic by drawdown from the 252d high at the signal"); dyn('drawdown', tr.dd)
