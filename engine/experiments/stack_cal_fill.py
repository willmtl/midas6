"""Calendar fills (user: "isnt the calendar not profitable at fill?", 2026-12-22). The stack's calendar() fills and marks
at mid; earlier runs found the QQQ double calendar loses at natural and is ~flat at half-spread on 15:50 quotes
(dcal_liquid.py). Charges each cycle phi x (entry natural - mid debit + exit mid - natural value) per side, phi 0.25 / 0.5 / 1,
on the new stack (expiry-day roll rule, calendars only when VIX > 13), live sizes and c6 a1.5 m2; c0 = no calendar.
Copy of stack_vix13_check.py. CSV engine/.cache/stack_cal_fill.csv, read with backend/stack_grid_read.py.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_cal_fill.py"""
PHI = [0.0]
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
for ph in (0.25, 0.5, 1.0):
    PHI[0] = ph; DP = calendar(0.15, 30, on=set(d for d in sess if VX[d] > 13))
    for c_, a_, m_ in ((3, 1.0, 1), (6, 1.5, 2)):
        add(f'c{c_} a{a_} m{m_} vix>13 fill {ph:.2f}', sp4, D=DP, a=a_, c=c_, m=m_)
PHI[0] = 0.0
for c_, a_, m_ in ((0, 1.0, 1), (3, 1.0, 1), (6, 1.5, 2)):
    add(f'c{c_} a{a_} m{m_} vix>13 mid', sp4, D=D13, a=a_, c=c_, m=m_)
'''
s = s.replace(old, new).replace("gap(0.10, 3 * a, a, cr, sa), gap(0.20, 3 * a, a, cr, sa)",
    "gap(0.10, NC.get(nm.split(' ', 1)[1], 0) * a, a, cr, sa), gap(0.20, NC.get(nm.split(' ', 1)[1], 0) * a, a, cr, sa)")
# margin interest on the calendar debit scales with c (stack_iter_check's flat 3% = its 3 calendars, 1% each)
s = s.replace('"deb = (0.03 + 0.02) * held"', '"deb = (0.01 * NC.get(nm.split(\' \', 1)[1], 3) + 0.02) * held"')
s = s.replace("W20 = []", "import pandas as pd; pd.DataFrame(G).to_csv(\"engine/.cache/stack_cal_fill.csv\")\nW20 = []")
s = s.replace("exec(open('engine/experiments/_stack_iter_helpers.py').read())", "exec(HS)")
HS = open('engine/experiments/_stack_iter_helpers.py').read().replace("deb = sum(r[s_ + 'mid'][0] for s_ in 'PC'); u = 0.01 * e[d] / deb",
    "deb = sum(r[s_ + 'mid'][0] for s_ in 'PC'); u = 0.01 * e[d] / deb; p[d] -= PHI[0] * u * sum(r[s_ + 'nat'][0] - r[s_ + 'mid'][0] + r[s_ + 'mid'][1] - r[s_ + 'nat'][1] for s_ in 'PC')", 1)
assert "PHI[0] * u" in HS
s = s[:s.index("W20 = []")] + "W20 = []\n"
exec(s.replace("reports/stack_iter_check.txt", "reports/stack_cal_fill_raw.txt"))
