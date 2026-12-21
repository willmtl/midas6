"""Stack realism (stack_realism.py) for A+D without H, 2026-12-19 (user: is the middle combo A+D best? then: run them all).
names: 'A+' in a name switches on A assignment + width need in stack_realism, so A alone is 'A+ only'.
shortcut: margin interest still charges the H debit (0.5% on share-held days); margin interest was ~0 in stack_realism.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_realism_ad.py"""
src = open('engine/experiments/stack_realism.py').read()
src = src.replace("O = t.bars.open", "V = {'wheel alone': 0 * e, 'A+ only daily': pA, 'D daily': pD, 'H daily': pH, 'A+D daily': pA + pD, 'A+H daily': pA + pH, 'D+H daily': pD + pH, 'A+D+H daily': pA + pD + pH}\nO = t.bars.open", 1)
exec(src[src.index('import numpy'):].replace("reports/stack_realism.txt", "reports/stack_realism_ad.txt"))
