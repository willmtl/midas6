"""Cash need of the stack with the debits added (user: "the m2 rows' cash need may be understated ... chekc"), 2026-12-22.
stack_realism's need() counts wheel puts / shares + held-shares put spread widths only; the monthly 2/8% put spread (m) and
the weekly calendars (c) are debits paid in cash and were left out. Adds m x the open spread's debit (logged per day) and
c x 1% (calendar debit; shortcut: counted on every day, one open per unit, an upper bound). Copy of stack_vix13_check.py.
Writes engine/reports/stack_cash_need.txt.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_cash_need.py"""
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
hs = open('engine/experiments/_stack_iter_helpers.py').read().replace("    for d in sess:\n", "    for d in sess:\n        if pos is not None: SDEB[d] = SDEB.get(d, 0.0) + pos['deb'] * 100 * pos['n']\n", 1)
s = s.replace("exec(open('engine/experiments/_stack_iter_helpers.py').read())", "SDEB = {}\nexec(HS)")
s = s[:s.index("W20 = []")] + """
cd = pd.Series(SDEB).reindex(sess).fillna(0.0) / e
out = ['cash need / equity with the debits: peak and days over cap (equity + one put); m2 rows count the spread twice', f"{'variant':38s} {'need as before':>15s} {'+ debits':>9s} {'days>cap before':>16s} {'after':>7s} {'avg spread debit':>17s}"]
for nm in ND:
    c_, m_ = (int(nm.split(' c')[1][0]), int(nm.split(' m')[1][0])) if ' m' in nm else (0, 0)
    tot = ND[nm] + m_ * cd + 0.01 * c_
    out.append(f"{nm:38s} {ND[nm].max():14.2f}x {tot.max():8.2f}x {(ND[nm] > 1 + cap1).mean():16.1%} {(tot > 1 + cap1).mean():7.1%} {(m_ * cd)[cd > 0].mean():17.2%}")
open('engine/reports/stack_cash_need.txt', 'w').write('\\n'.join(out) + '\\n')
print('\\n'.join(out))
"""
#s = s.replace("W20 = []", "import pandas as pd; pd.DataFrame(G).to_csv(\"engine/.cache/stack_vix13.csv\")\nW20 = []")
import pandas as pd
HS = hs
exec(s.replace("reports/stack_iter_check.txt", "reports/stack_cash_need_raw.txt"))
