"""Sharpe 2.5 on the live stack alone (user goal 2026-12-21: "reach sharpe 2.5 without mixing"): joint grid of the stack's own
market-state gates on calendar opens and put spread buys (c4a1/c5a1.5, m2); was: leg sizes, calendar count c (2..6, live 3), held-shares put spread a (1 / 1.5), 2/8% put spread m (0 / 1 / 2, take 4x).
Copy of stack_iter_check.py with only the variants changed; gap/margin checks dropped. Writes engine/.cache/stack_gate.csv.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_gate_grid.py"""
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
CAL = {'all': D0}
for nm_, m_ in (('ts<1.0', TS < 1.0), ('ts<0.95', TS < 0.95), ('vix>15', VX > 15), ('vix<25', VX < 25), ('vix 15-30', (VX > 15) & (VX < 30))):
    CAL[nm_] = calendar(0.15, 30, on=on(m_))
SPR = {'all': spread(fr=F3, k=4)}
for nm_, m_ in (('vix<20', VX < 20), ('vix<25', VX < 25), ('vix>15', VX > 15), ('ts<1.0', TS < 1.0)):
    SPR[nm_] = spread(fr=F3 & on(m_), k=4)
for cn, D_ in CAL.items():
    for sn, sp_ in SPR.items():
        for c_, a_ in ((4, 1.0), (5, 1.5)):
            add(f'cal {cn} spr {sn} c{c_} a{a_}', sp_, D=D_, a=a_, c=c_, m=2)
'''
s = s.replace(old, new).replace('"reports/stack_iter_check.txt")', '"reports/stack_gate_grid.txt")')
# margin interest scales with the legs as in stack_sharpe_grid.py (live 3% calendar = c 3, ~2% put spread = m 1), same basis as stack_grid.csv
s = s.replace('"deb = (0.03 + 0.02) * held"', '"deb = (0.01 * CM.get(nm.split(\' \', 1)[1], (3, 1))[0] + 0.02 * CM.get(nm.split(\' \', 1)[1], (3, 1))[1]) * held"')
s = s[:s.index("W20 = []")] + "import pandas as pd\npd.DataFrame(G).to_csv('engine/.cache/stack_gate.csv')\nprint('saved', len(G))\n"
exec(s)
