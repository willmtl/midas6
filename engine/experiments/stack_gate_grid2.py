"""Sharpe 2.5 on the live stack alone (user goal 2026-12-21: "reach sharpe 2.5 without mixing"): joint grid of the stack's own
neighbours of the calendar VIX>15 gate (VIX 13-20, c4-6, a1/1.5, m2); was: leg sizes, calendar count c (2..6, live 3), held-shares put spread a (1 / 1.5), 2/8% put spread m (0 / 1 / 2, take 4x).
Copy of stack_iter_check.py with only the variants changed; gap/margin checks dropped. Writes engine/.cache/stack_gate2.csv.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_gate_grid2.py"""
s = open('engine/experiments/stack_iter_check.py').read()
old = s[s.index("def add(nm, sp, D=None, a=1.0):"):s.index("O = t.bars.open\"\"\"")]
new = '''CM = {}
def add(nm, sp, D=None, a=1.0, c=3, m=1):
    p, L = sp
    L = [(d, end, k1, k2, n * m) for d, end, k1, k2, n in L]
    CR[nm] = [(d, end, k1, n) for d, end, k1, k2, n in L] + [(d, end, k2, -n) for d, end, k1, k2, n in L]
    V[f'A+3D {nm}'] = a * pA + c * (D0 if D is None else D) + m * p; AS[nm] = a; CM[nm] = (c, m)
import engine.data as DA
VX = DA.fred('VIXCLS').reindex(sess, method='ffill').shift(1); TS = (VX / DA.fred('VXVCLS').reindex(sess, method='ffill').shift(1))
def on(m): return set(d for d in sess if m[d])
CAL = {f'vix>{v}': calendar(0.15, 30, on=on(VX > v)) for v in (13, 14, 15, 16, 17, 18, 20)}
SPR = {'all': spread(fr=F3, k=4), 'vix<25': spread(fr=F3 & on(VX < 25), k=4)}
for cn, D_ in CAL.items():
    for sn, sp_ in SPR.items():
        for c_, a_ in ((4, 1.0), (5, 1.0), (5, 1.5), (6, 1.5)):
            add(f'cal {cn} spr {sn} c{c_} a{a_}', sp_, D=D_, a=a_, c=c_, m=2)
'''
s = s.replace(old, new).replace('"reports/stack_iter_check.txt")', '"reports/stack_gate_grid2.txt")')
# margin interest scales with the legs as in stack_sharpe_grid.py (live 3% calendar = c 3, ~2% put spread = m 1), same basis as stack_grid.csv
s = s.replace('"deb = (0.03 + 0.02) * held"', '"deb = (0.01 * CM.get(nm.split(\' \', 1)[1], (3, 1))[0] + 0.02 * CM.get(nm.split(\' \', 1)[1], (3, 1))[1]) * held"')
s = s[:s.index("W20 = []")] + "import pandas as pd\npd.DataFrame(G).to_csv('engine/.cache/stack_gate2.csv')\nprint('saved', len(G))\n"
exec(s)
