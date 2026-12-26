"""Ideas 366-374 (engine/reports/new_ideas_2026-12-27.md), 2026-12-27: live stack rerun (stack_var.py VAR=base) with extra rows.
Keeps the take-profit grid 3x-6x (371), adds rows from n366_374_inj.py (366-370, 373), and CDTEX=<days> sets the covered-call
target DTE of the live QQQ wheel (374). Output engine/.cache/studies/n100d_stack_<TAG>.csv (+ wheel / diag), TAG = base + TAGX.
  QUOTE=15:50 TK=QQQ THREADS=1 VAR=base [CDTEX=10 TAGX=_cdte10 INJ=0] python -u -W ignore engine/experiments/_run_cached.py <this>"""
import os
os.environ.setdefault('VAR', 'base')
s = open('engine/experiments/ideas100c/stack_var.py').read()
r = [("for k in (3, 4, 5, 6):\", \"for k in (4,):\")", "for k in (3, 4, 5, 6):\", \"for k in (3, 4, 5, 6):\")"),
     ("assert '/tmp/n100c_realism.txt' in s and 'for k in (4,):' in s", "assert '/tmp/n100c_realism.txt' in s"),
     ("    eq, log = _wheel(bt, tk, *a, **k)\n", "    if os.environ.get('CDTEX'):\n        k['cdte'] = int(os.environ['CDTEX'])\n    eq, log = _wheel(bt, tk, *a, **k)\n"),
     ("n100c_stack_{TAG}", "n100d_stack_{TAG}"), ("n100c_wheel_{TAG}", "n100d_wheel_{TAG}"), ("n100c_diag_{TAG}", "n100d_diag_{TAG}")]
if os.environ.get('INJ', '1') == '1':
    r.append(("\"for a_ in ():\")", "\"exec(open('engine/experiments/ideas100d/n366_374_inj.py').read())\\nfor a_ in ():\")"))
for a, b in r:
    assert s.count(a) == 1, a
    s = s.replace(a, b)
exec(s)
