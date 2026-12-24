"""Settles two open contradictions of the live stack (2026-12-24, user: "do it all"): (1) the held-shares bull put spread was
dropped on the 2026-12-16 wheel (log 'The three open leads stacked') but live code and later stack runs still carry it;
(2) calendars only when the prior VIX close > 13 are adopted in the log but not in live code.
Recombines the live stack's per-leg daily returns (engine/.cache/studies/ttt_stack_legs.parquet, ttt_stack_legs.py:
tot = wheel + held spread + 3x calendar + 2/8% put spread + adj + mgn) instead of a full rebuild (the rebuild ran > 40 min).
shortcut: the gate zeroes a whole weekly calendar cycle (sessions after the last session of a week through the next one)
when VIX's close the day before its opening day is <= 13; the rebuild's cycle dates may differ by a day around holidays.
  deck-stack exec backend -- sh -c "PYTHONPATH=/app python engine/experiments/stack_live_fix.py" > engine/reports/stack_live_fix.txt"""
import pandas as pd
import engine.data as DA

L = pd.read_parquet('engine/.cache/studies/ttt_stack_legs.parquet')
sess = L.index
VX = DA.fred('VIXCLS').reindex(sess, method='ffill').shift(1)
wk = sess.to_series().groupby(sess.to_period('W-FRI')).transform('max')   # last session of each week = calendar open day
opn = wk.shift(1).where(wk.shift(1) != wk).ffill()                          # the open day of the cycle a session belongs to
on = (VX.reindex(opn.values).values > 13)
on[pd.isna(opn.values)] = True
Dg = L.D * on
V = {'live (held spread, all calendars)': L.tot, 'no held spread': L.tot - L.A,
     'calendars VIX>13': L.tot - L.D + Dg, 'no held spread, calendars VIX>13': L.tot - L.A - L.D + Dg}
sh = lambda r: r.mean() / r.std() * 252 ** .5
cg = lambda r: ((1 + r).prod() ** (252 / len(r)) - 1) * 100
dd = lambda r: ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100
IS, OOS = slice(None, '2023-12-31'), slice('2024-01-01', None)
print(f"{sess[0].date()} to {sess[-1].date()}, calendar cycles on (VIX>13): {on.mean():.0%} of sessions")
for k, r in V.items():
    print(f"{k:<36} {cg(r):6.2f} / {sh(r):.2f} / {dd(r):6.2f}   IS {cg(r[IS]):6.2f} / {sh(r[IS]):.2f} / {dd(r[IS]):6.2f}"
          f"   OOS {cg(r[OOS]):6.2f} / {sh(r[OOS]):.2f} / {dd(r[OOS]):6.2f}")
b = V['live (held spread, all calendars)']
for k, r in list(V.items())[1:]:
    m = (r - b).groupby(sess.to_period('M')).sum() * 100
    for per, sl in (('IS', slice(None, '2023-12')), ('OOS', slice('2024-01', None))):
        y = m[sl].sort_values()
        print(f"{k} minus live, monthly {per}: sum {y.sum():+.1f}% ex top5 {y.iloc[:-5].sum():+.1f}% "
              f"worst5 {y.iloc[:5].sum():+.1f}% best5 {y.iloc[-5:].sum():+.1f}% up {(y > 0).mean():.0%}")
y = (L.A * 100).groupby(sess.to_period('M')).sum().sort_values()
print('held spread alone, worst months:', ', '.join(f"{p} {v:+.2f}%" for p, v in y.iloc[:5].items()),
      '| best:', ', '.join(f"{p} {v:+.2f}%" for p, v in y.iloc[-5:].items()))
y = (L.D * ~on * 100).groupby(sess.to_period('Y')).sum()
print('calendar P&L given up by the gate, by year:', ', '.join(f"{p} {v:+.2f}%" for p, v in y.items()))
pd.DataFrame(V).to_csv('engine/.cache/stack_live_fix.csv')
