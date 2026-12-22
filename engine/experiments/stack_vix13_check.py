"""Checks on the picked "calendars only when VIX > 13" stack before it goes live (user: "this is good", then "check before
going live"), 2026-12-21: the VIX>13 calendar gate at the live sizes (c3 a1 m1), and the -10% / -20% gap and the IBKR margin
cushion for c6 a1.5 m2 and its neighbours. Copy of stack_iter_check.py with the variants changed; the gap charges 1% of
equity per calendar (c, as stack_iter_check charged 3). Writes engine/reports/stack_vix13_check.txt.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_vix13_check.py"""
s = open('engine/experiments/stack_iter_check.py').read()
old = s[s.index("def add(nm, sp, D=None, a=1.0):"):s.index("O = t.bars.open\"\"\"")]
new = '''NC = {}
def add(nm, sp, D=None, a=1.0, c=3, m=1):
    p, L = sp
    L = [(d, end, k1, k2, n * m) for d, end, k1, k2, n in L]
    CR[nm] = [(d, end, k1, n) for d, end, k1, k2, n in L] + [(d, end, k2, -n) for d, end, k1, k2, n in L]
    V[f'A+3D {nm}'] = a * pA + c * (D0 if D is None else D) + m * p; AS[nm] = a; NC[nm] = c
import engine.data as DA
VX = DA.fred('VIXCLS').reindex(sess, method='ffill').shift(1)
D13 = calendar(0.15, 30, on=set(d for d in sess if VX[d] > 13))
sp4 = spread(fr=F3, k=4)
for c_, a_, m_ in ((3, 1.0, 1), (4, 1.0, 2), (5, 1.5, 2), (6, 1.5, 2)):
    add(f'c{c_} a{a_} m{m_} cal all', sp4, a=a_, c=c_, m=m_)
    add(f'c{c_} a{a_} m{m_} cal vix>13', sp4, D=D13, a=a_, c=c_, m=m_)
'''
s = s.replace(old, new).replace("gap(0.10, 3 * a, a, cr, sa), gap(0.20, 3 * a, a, cr, sa)",
    "gap(0.10, NC.get(nm.split(' ', 1)[1], 0) * a, a, cr, sa), gap(0.20, NC.get(nm.split(' ', 1)[1], 0) * a, a, cr, sa)")
# margin interest on the calendar debit scales with c (stack_iter_check's flat 3% = its 3 calendars, 1% each)
s = s.replace('"deb = (0.03 + 0.02) * held"', '"deb = (0.01 * NC.get(nm.split(\' \', 1)[1], 3) + 0.02) * held"')
s = s.replace("W20 = []", "import pandas as pd; pd.DataFrame(G).to_csv(\"engine/.cache/stack_vix13.csv\")\nW20 = []")
s = s[:s.index("ks = [nm")] + "open('engine/reports/stack_vix13_check.txt', 'w').write('\\n'.join(out) + '\\n')\nprint('\\n'.join(out))\n"
exec(s.replace("reports/stack_iter_check.txt", "reports/stack_vix13_check_raw.txt"))
