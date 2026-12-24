"""-10%/-20% overnight gap rows for the no-calendar picks (stack_nocal_grid.md left them out: stack_cal_fill.py truncates
before the gap section). Same engine; raw output engine/reports/stack_nocal_gap_raw.txt."""
s = open('engine/experiments/stack_cal_fill.py').read()
i, j = s.index("for ph in (0.25, 0.5, 1.0):"), s.index("'''\ns = s.replace(old, new)")
s = s[:i] + "for a_, m_ in ((1.5, 2), (2.0, 2)):\n    add(f'c0 a{a_} m{m_} mid', sp4, D=D13, a=a_, c=0, m=m_)\nadd('c3 a1.0 m1 vix>13 mid', sp4, D=D13)\nadd('c6 a1.5 m2 vix>13 mid', sp4, D=D13, a=1.5, c=6, m=2)\n" + s[j:]
# keep the gap section, drop only the walk-forward block (needs 'take' variants)
s = s.replace('s = s[:s.index("W20 = []")] + "W20 = []\\n"', 's = s[:s.index("ks = [nm")] + s[s.index("open(\'engine/reports/stack_iter_check.txt\'"):]')
assert 'ks = [nm")] +' in s
exec(s.replace('"reports/stack_iter_check.txt", "reports/stack_cal_fill_raw.txt"', '"reports/stack_iter_check.txt", "reports/stack_nocal_gap_raw.txt"').replace('engine/.cache/stack_cal_fill.csv', 'engine/.cache/stack_nocal_gap.csv'))
