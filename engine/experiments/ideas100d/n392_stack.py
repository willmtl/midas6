"""Idea 392 (2026-12-27): live stack rerun with the put delta 0.20 -> 0.15 while >= 15 shares-leg slots are open at the prior close.
Reuses ideas100c/stack_var.py VAR=share with its trigger file swapped for engine/.cache/studies/n392_swingbook.csv (written by
n388_399_mix.py SEC=392p: 0.9 when >= 15 open -> put delta 0.15, else 0.6 -> 0.20). Output n100c_stack_share_d392.csv.
Usage: deck-stack exec backend -- timeout 7000 env PYTHONPATH=/app QUOTE=15:50 TK=QQQ THREADS=1 VAR=share TAGX=_d392 python -W ignore
       engine/experiments/_run_cached.py engine/experiments/ideas100d/n392_stack.py"""
import os
assert os.environ.get('VAR') == 'share' and os.environ.get('TAGX') == '_d392'
_src = open('engine/experiments/ideas100c/stack_var.py').read()
assert _src.count('n100c_stackshare.csv') == 1
exec(compile(_src.replace('n100c_stackshare.csv', 'n392_swingbook.csv'), 'engine/experiments/ideas100c/stack_var.py', 'exec'))
