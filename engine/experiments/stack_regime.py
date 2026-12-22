"""Regime gates on the two weakest live parts (user: "we should do those 2 depending on the situation like moving average"),
2026-12-19. Live stack (wheel + held-shares put spread + weekly double calendar 3% + 2%/8% put spread, 4x take profit); the
weekly double calendar is only opened, and the 2%/8% put spread only bought, on days the gate allows (a skipped put spread
buy leaves the old one running to its expiry). Gates read the previous session's close: QQQ above / below its 50- or
200-day average, 20-day realized vol below / above its 1-year median. All 8 x 8 calendar / put spread gate pairs (user: "run the regime test all the possibilities"); pair picked on IS (2020-23) by all-in Sharpe, read on
OOS (2024+). Copy of stack_iter_check.py with only the variants, the walk-forward list and the report name changed.
shortcut: margin interest still charges the full 3% calendar debit on share-held days, gate or not (slightly conservative).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_regime.py"""
src = open('engine/experiments/stack_iter_check.py').read()
a, b = src.index("base = spread(fr=F3)"), src.index("O = t.bars.open\"\"\"")
gates = '''C_ = t.bars.close
ma50, ma200 = C_.rolling(50).mean(), C_.rolling(200).mean()
rv = np.log(C_).diff().rolling(20).std()
G_ = {'QQQ > 50d': C_ > ma50, 'QQQ < 50d': C_ < ma50, 'QQQ > 200d': C_ > ma200, 'QQQ < 200d': C_ < ma200,
      'calm vol': rv < rv.rolling(252).median(), 'high vol': rv > rv.rolling(252).median()}
G_ = {k: set(sess[v.shift(1).reindex(sess).fillna(True).astype(bool).values]) for k, v in G_.items()}   # previous close
CAL = {'always': D0, 'off': 0 * D0, **{f'if {g}': calendar(0.15, 30, on=G_[g]) for g in G_}}
PS = {'always': spread(fr=F3, k=4), 'off': (0 * D0, []), **{f'if {g}': spread(fr=F3 & G_[g], k=4) for g in G_}}
for c_, dpath in CAL.items():                                          # every calendar gate x every put spread gate
    for s_, sp in PS.items():
        add('base (mid)' if c_ == s_ == 'always' else f'cal {c_} | put spread {s_}', sp, D=dpath)
'''
src = src[:a] + gates + src[b:]
src = src.replace("ks = [nm for nm in G if 'take' in nm and 'held' not in nm]", "ks = [nm for nm in G if nm != 'wheel alone']")
src = src.replace("reports/stack_iter_check.txt", "reports/stack_regime.txt")  # both the realism table (w) and the checks (a)
exec(src)
