"""Synthetic 1999-2026 crash test (wheel_synth_crash_gated's sim2, same calibration) of the winged extra put found on real
2020+ chains (wheel_extra_put_wing): bull put 0.10/0.02 x2 / x3 and 0.20/0.02 x2 vs the naked 0.10 / 0.20 put x2 and the
plain wheel, every held-no-call day, 7-day; dot-com and 2008 windows. Max Reg T maintenance / equity."""
src = open('engine/experiments/wheel_synth_crash_gated.py').read()
exec(src[:src.index('PUT, BULL, RR =')])   # sim2 and helpers without the original run loop
# shortcut: smile_ratios.py stops at 0.05 delta; the 0.02 wing's ratio is extrapolated linearly from 0.10 / 0.05
SMILE['P0.02_7'] = SMILE['P0.05_7'] + (SMILE['P0.05_7'] - SMILE['P0.10_7']) * 0.6
print(f"P0.02_7 smile ratio {SMILE['P0.02_7']:.3f}")

lo, hi = 0.3, 2.0
for _ in range(25):
    m = (lo + hi) / 2; lo, hi = (m, hi) if cagr(sim2(m, '2020-03-02')[0]) < .3131 else (lo, m)
print(f"calibrated m = {m:.3f}; cagr / sharpe / max dd | max maintenance / equity")
for lab, a, b in (('1999-03..2026', '1999-03-10', None), ('dot-com 2000-03..2002-10', '2000-03-10', '2002-10-09'),
                  ('2008 2007-10..2009-03', '2007-10-31', '2009-03-09'), ('2020-03..2026', '2020-03-02', None)):
    print(lab)
    for name, k2, legs in (('wheel only', 0, (('P', 0.20, -1),)), ('put 0.10 x2', 2, (('P', 0.10, -1),)),
                           ('put 0.20 x2', 2, (('P', 0.20, -1),)), ('bull put 0.10/0.02 x2', 2, (('P', 0.10, -1), ('P', 0.02, 1))),
                           ('bull put 0.10/0.02 x3', 3, (('P', 0.10, -1), ('P', 0.02, 1))),
                           ('bull put 0.20/0.02 x2', 2, (('P', 0.20, -1), ('P', 0.02, 1)))):
        e, q = sim2(m, a, b, k2, None, legs, 7)
        print(f"  {name:22s} {st(e)} | maint max {q.max():.2f}", flush=True)
