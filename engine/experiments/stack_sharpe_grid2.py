"""Sharpe 2.5 on the live stack alone (user goal 2026-12-21: "reach sharpe 2.5 without mixing"): joint grid of the stack's own
leg sizes, calendar count c (2..6, live 3), held-shares put spread a (1 / 1.5), 2/8% put spread m (0 / 1 / 2, take 4x).
Copy of stack_iter_check.py with only the variants changed; gap/margin checks dropped. Writes engine/.cache/stack_grid2.csv.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_sharpe_grid2.py"""
s = open('engine/experiments/stack_iter_check.py').read()
old = s[s.index("def add(nm, sp, D=None, a=1.0):"):s.index("O = t.bars.open\"\"\"")]
new = '''CM = {}
def add(nm, sp, D=None, a=1.0, c=3, m=1):
    p, L = sp
    L = [(d, end, k1, k2, n * m) for d, end, k1, k2, n in L]
    CR[nm] = [(d, end, k1, n) for d, end, k1, k2, n in L] + [(d, end, k2, -n) for d, end, k1, k2, n in L]
    V[f'A+3D {nm}'] = a * pA + c * (D0 if D is None else D) + m * p; AS[nm] = a; CM[nm] = (c, m)
t4 = spread(fr=F3, k=4)
for c_ in (3, 4, 5):
    for a_ in (1.0, 1.5, 2.0):
        for m_ in (2, 3, 4):
            add(f'c{c_} a{a_} m{m_}', t4, a=a_, c=c_, m=m_)
'''
s = s.replace(old, new)
# margin interest scales with the legs (live 3% calendar = c 3, ~2% put spread = m 1); the realism table goes to this script's own report
s = s.replace('"deb = (0.03 + 0.02) * held"', '"deb = (0.01 * CM.get(nm.split(\' \', 1)[1], (3, 1))[0] + 0.02 * CM.get(nm.split(\' \', 1)[1], (3, 1))[1]) * held"')
s = s.replace('"reports/stack_iter_check.txt")', '"reports/stack_sharpe_grid2.txt")')
s = s[:s.index("W20 = []")] + "import pandas as pd\npd.DataFrame(G).to_csv('engine/.cache/stack_grid2.csv')\nprint('saved', len(G))\n"
exec(s)
