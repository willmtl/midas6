# Idea 100: same QQQ end price, different path. 30-session windows where QQQ ends -2% to -10% from the start;
# "V" = the window low is at least 6% under the end (sharp drop, rebound), "slow" = low within 1.5% of the end (grind down).
# Live stack daily equity (stack_iter_check "A+3D take 4x, wait") return over the window and the next 30 sessions.
# Windows thinned to non-overlapping per path type. The stack sim itself (assignments, hedge exits) only runs in the backend,
# so this scores the outcome, not the mechanics.
import numpy as np, pandas as pd
E = pd.read_csv('stack_iter_check.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
Y = pd.read_parquet('yf.parquet'); q = Y['QQQ']['Close'].reindex(E.index).ffill()
N = 30; rows = []
for i in range(len(E) - N):
    w = q.iloc[i:i + N + 1]; end = w.iloc[-1] / w.iloc[0] - 1; low = w.min() / w.iloc[0] - 1
    if not -.10 <= end <= -.02: continue
    kind = 'V' if low <= end - .06 else 'slow' if low >= end - .015 else None
    if kind is None: continue
    fwd = E.iloc[min(i + 2 * N, len(E) - 1)] / E.iloc[i + N] - 1 if i + N < len(E) - 1 else np.nan
    rows.append(dict(start=E.index[i], kind=kind, qqq=end, low=low, stk=E.iloc[i + N] / E.iloc[i] - 1, stack_dd=(E.iloc[i:i + N + 1] / E.iloc[i:i + N + 1].cummax() - 1).min(), fwd=fwd))
R = pd.DataFrame(rows); keep = []
for k, g in R.groupby('kind'):
    last = None
    for _, r in g.iterrows():
        if last is None or (r.start - last).days > 45: keep.append(r); last = r.start
K = pd.DataFrame(keep)
pd.set_option('display.width', 200)
print(K.assign(start=K.start.dt.date).round(3).to_string(index=False))
for n, p in (('IS 2020-23', K[K.start < '2024']), ('OOS 2024+', K[K.start >= '2024'])):
    for k, g in p.groupby('kind'):
        print(f"{n} {k:5s} n {len(g):2d} | QQQ {g.qqq.median():+.3f} | stack window median {g.stk.median():+.3f} (worst {g.stk.min():+.3f}) | stack max dd median {g.stack_dd.median():+.3f} | next 30 median {g.fwd.median():+.3f}")
