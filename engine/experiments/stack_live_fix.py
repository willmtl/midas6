"""Settles two open contradictions of the live stack (2026-12-24, user: "do it all"): (1) the held-shares bull put spread was
dropped on the 2026-12-16 wheel (log 'The three open leads stacked') but live code and every later stack run still carry it;
(2) calendars only when the prior VIX > 13 are adopted in the log but not in live code. Same build as stack_iter_check.py
(live stack 'take 4x, wait'), variants: held spread x0, calendars gated on prior VIX > 13, both. Writes
engine/.cache/stack_live_fix.csv (daily equity).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_live_fix.py"""
s = open('engine/experiments/stack_iter_check.py').read()
old = s[s.index("for k in (3, 4, 5, 6):"):s.index("O = t.bars.open\"\"\"")]
new = '''import engine.data as DA
VX = DA.fred('VIXCLS').reindex(sess, method='ffill').shift(1)
DV = calendar(0.15, 30, on=set(d for d in sess if VX[d] > 13))
add('take 4x, wait', spread(fr=F3, k=4))
add('take 4x, no held spread', spread(fr=F3, k=4), a=0.0)
add('take 4x, cal VIX>13', spread(fr=F3, k=4), D=DV)
add('take 4x, cal VIX>13, no held spread', spread(fr=F3, k=4), D=DV, a=0.0)
'''
s = s.replace(old, new).replace('"reports/stack_iter_check.txt")', '"reports/stack_live_fix.txt")')
s = s[:s.index("W20 = []")] + "import pandas as pd\npd.DataFrame(G).to_csv('engine/.cache/stack_live_fix.csv')\nprint('saved', list(G))\n"
exec(s)
