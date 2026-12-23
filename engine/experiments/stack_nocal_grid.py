"""No calendar (user: "ok we will try it without callendar", 2026-12-23): c0 with bigger held-shares put spread (a) and
monthly put spread (m), to see what replaces c6 a1.5 m2 without the calendar's fill cost. Reuses stack_cal_fill.py;
raw output engine/reports/stack_nocal_grid_raw.txt."""
s = open('engine/experiments/stack_cal_fill.py').read()
i, j = s.index("for ph in (0.25, 0.5, 1.0):"), s.index("'''\ns = s.replace(old, new)")
s = s[:i] + "for a_, m_ in ((1.0, 1), (1.5, 1), (1.0, 2), (1.5, 2), (2.0, 2), (1.5, 3), (2.0, 3)):\n    add(f'c0 a{a_} m{m_} mid', sp4, D=D13, a=a_, c=0, m=m_)\nadd('c3 a1.0 m1 vix>13 mid', sp4, D=D13)\nadd('c6 a1.5 m2 vix>13 mid', sp4, D=D13, a=1.5, c=6, m=2)\n" + s[j:]
exec(s.replace('"reports/stack_iter_check.txt", "reports/stack_cal_fill_raw.txt"', '"reports/stack_iter_check.txt", "reports/stack_nocal_grid_raw.txt"').replace('engine/.cache/stack_cal_fill.csv', 'engine/.cache/stack_nocal_grid.csv'))
