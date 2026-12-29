"""Description of Test A's IS result (no rule change): where the heavy trades sit, and the same comparison without duplicate listings."""
import sys, io, contextlib; sys.path.insert(0, 'engine/experiments/buyback_verify')
with contextlib.redirect_stdout(io.StringIO()): import test_a_returns as R
T = R.T; T['c'] = T.t.map(__import__('test_a').M)
print("\n=== concentration (description only)"); print(" heavy trades by entry year:", T[T.g == 'heavy'].d_in.dt.year.value_counts().sort_index().to_dict(), "| other:", T[T.g == 'other'].d_in.dt.year.value_counts().sort_index().to_dict())
D = T.drop_duplicates(['c', 'd_in']); print(f" same company listed more than once on one entry day: {len(T)-len(D)} extra rows of {len(T)}")
for lab, q in (('IS, one row per company-day', D[D.IS]), ('IS 2020 only, one row per company-day', D[D.d_in.dt.year == 2020]), ('IS without 2020, one row per company-day', D[D.IS & (D.d_in.dt.year != 2020)])):
    q = q[q.g != 'unknown']; h, o = q.r[q.g == 'heavy'], q.r[q.g == 'other']; n, (lo, hi) = R.ci(q)
    print(f"  {lab}: heavy n {len(h)} {100*h.mean():+.2f}% win {100*(h>0).mean():.0f}%, other n {len(o)} {100*o.mean():+.2f}% win {100*(o>0).mean():.0f}%, diff {100*(h.mean()-o.mean()):+.2f} pp, CI [{lo:+.2f}, {hi:+.2f}] over {n} months")
