"""Fixed schedules for the monthly 3% crash put (no random, no signal) on wheel + held-shares put spread + weekly double
calendar, stack realism all-in, 2026-12-19 (user: "i dont like random" after the selective-put placebo).
Every 2nd / 3rd month (both phases), or every month at quarter size (ratio 0.25 instead of 0.5).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_ad_crash_schedule.py"""
src = open('engine/experiments/stack_realism.py').read()
legs = """allf = sorted(HB['first'])
V = {'wheel alone': 0 * e, 'A+D daily': pA + pD, 'A+D + 3% put every month': pA + pD + pH,
     'A+D + 3% put every month quarter size': pA + pD + overlay_b(e, otm=0.03, ratio=0.25, k=1e9)}
for m in (2, 3):
    for ph in range(m):
        HB['first'] = set(allf[ph::m])
        V[f'A+D + 3% put every {m} months start {ph}'] = pA + pD + overlay_b(e, otm=0.03, k=1e9)
O = t.bars.open"""
exec(src[src.index('import numpy'):].replace("O = t.bars.open", legs, 1).replace("reports/stack_realism.txt", "reports/stack_ad_crash_schedule.txt"))
