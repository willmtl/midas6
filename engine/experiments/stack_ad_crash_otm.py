"""Wheel + held-shares put spread + weekly double calendar + monthly crash put at 3/4/5/7% OTM (half size, ~30 DTE),
stack realism all-in, 2026-12-19 (user: "what about a 5% crash put instead").
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_ad_crash_otm.py"""
src = open('engine/experiments/stack_realism.py').read()
legs = """V = {'wheel alone': 0 * e, 'A+D daily': pA + pD}
for o in (0.03, 0.04, 0.05, 0.07):
    V[f'A+D + monthly {o:.0%} put'] = pA + pD + overlay_b(e, otm=o, k=1e9)
O = t.bars.open"""
exec(src[src.index('import numpy'):].replace("O = t.bars.open", legs, 1).replace("reports/stack_realism.txt", "reports/stack_ad_crash_otm.txt"))
