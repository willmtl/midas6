"""Monthly 3% crash put (half size, ~30 DTE) bought only after QQQ rose >= x% over the prior month, on wheel + held-shares
put spread + weekly double calendar, stack realism all-in, 2026-12-19 (user: "buy a protective put when market went up 5% in a month").
Placebo: same number of random months, 20 seeds. Months not chosen: no new put (an open one runs to expiry).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_ad_crash_selective.py"""
src = open('engine/experiments/stack_realism.py').read()
legs = """allf = sorted(HB['first']); r21 = (S / S.shift(21) - 1).shift(1)  # to the prior close: the put is bought at d's close
V = {'wheel alone': 0 * e, 'A+D daily': pA + pD, 'A+D + 3% put every month': pA + pD + pH}
for x in (0.0, 0.03, 0.05, 0.07):
    HB['first'] = set(d for d in allf if r21[d] >= x)
    V[f'A+D + put after month >= +{x:.0%} ({len(HB["first"])}/{len(allf)} mo)'] = pA + pD + overlay_b(e, otm=0.03, k=1e9)
HB['first'] = set(d for d in allf if r21[d] < 0)
V[f'A+D + put after down month ({len(HB["first"])} mo)'] = pA + pD + overlay_b(e, otm=0.03, k=1e9)
n5 = sum(r21[d] >= 0.05 for d in allf); rng = np.random.default_rng(0)
for i in range(20):
    HB['first'] = set(rng.choice(allf, n5, replace=False))
    V[f'placebo {i}'] = pA + pD + overlay_b(e, otm=0.03, k=1e9)
O = t.bars.open"""
exec(src[src.index('import numpy'):].replace("O = t.bars.open", legs, 1).replace("reports/stack_realism.txt", "reports/stack_ad_crash_selective.txt"))
