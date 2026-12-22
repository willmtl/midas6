"""Which part of the live stack makes the money (user: "what makes more money the wheel or the calendar"), 2026-12-19.
Each part's $ P&L on the wheel-alone equity path (not compounded), from stack_iter_check.py's legs: wheel, held-shares put
spread (pA), weekly double calendar 3x (3 x D0), 2%/8% put spread with the 4x take profit; % of start a year, daily Sharpe.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_parts.py"""
src = open('engine/experiments/stack_iter_check.py').read()
exec(src)                                                               # reruns the check (same report), keeps its legs
parts = {'wheel': e - e.iloc[0], 'held-shares put spread': pA, 'weekly double calendar (3%)': 3 * D0,
         '2%/8% put spread, take 4x': spread(fr=F3, k=4)[0]}
yrs = len(sess) / 252
out = [f"Stack parts, {sess[0]:%Y-%m-%d} to {sess[-1]:%Y-%m-%d}, start {e.iloc[0]:,.0f}; $ on the wheel-alone path, not compounded.",
       f"{'part':30s} {'total $':>12s} {'% start/yr':>10s} {'share':>6s} {'Sharpe':>6s}  {'IS %/yr':>7s} {'OOS %/yr':>8s}"]
tot = sum(p.iloc[-1] - p.iloc[0] for p in parts.values())
for nm, p in parts.items():
    d = p.diff().fillna(0) / e.shift(1).bfill()
    pe = lambda m: p.diff().fillna(0)[m].sum() / e.iloc[0] / (len(p[m]) / 252) * 100   # OOS includes its first day
    out.append(f"{nm:30s} {p.iloc[-1] - p.iloc[0]:12,.0f} {(p.iloc[-1] - p.iloc[0]) / e.iloc[0] / yrs * 100:10.1f}"
               f" {(p.iloc[-1] - p.iloc[0]) / tot:6.0%} {d.mean() / d.std() * 252 ** 0.5:6.2f}  {pe(IS):7.1f} {pe(OOS):8.1f}")
open('engine/reports/stack_parts.txt', 'w').write('\n'.join(out) + '\n')
print('\n'.join(out))
