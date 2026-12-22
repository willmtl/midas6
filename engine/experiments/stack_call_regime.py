"""Regime-gated rolled long call on top of the live stack (user: "all those variants for rolled call could be gated"),
2026-12-19. lcall from stack_long_call.py, gates from stack_regime.py (previous close: QQQ above / below its 50- or 200-day
average, 20-day realized vol below / above its 1-year median) plus indicators (user: "also gate by indicator"): RSI14 above /
below 50, below 30; MACD(12,26) above / below its 9-day signal; 20-day average above the 50-day. The call is held only on gate days: closed at mid the day the
gate turns off, re-bought the first gate day after. All calls of stack_long_call.py (user: "try all
possibilities"): 0.30 / 0.50 / 0.70d at 30 / 60 DTE rolled monthly, deep 0.90 / 0.95d 60 DTE rolled monthly or at 14 / 21 DTE
left; x0.25 / 0.5 / 1.0 equity; 13 gates (always + 12) = 468 variants. Pair picked on IS (2020-23) by all-in Sharpe, read on OOS (2024+).
shortcut: same as stack_long_call.py (gap columns, margin interest and cash need ignore the call).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_call_regime.py"""
src = open('engine/experiments/stack_iter_check.py').read()
a, b = src.index("base = spread(fr=F3)"), src.index("O = t.bars.open\"\"\"")
lc, rg = open('engine/experiments/stack_long_call.py').read(), open('engine/experiments/stack_regime.py').read()
v = lc[lc.index("def lcall"):lc.index("add('base (mid)'")] + rg[rg.index("C_ = t.bars.close"):rg.index("CAL = {")] + '''dC = C_.diff()
rsi = 100 - 100 / (1 + dC.clip(lower=0).ewm(alpha=1 / 14).mean() / (-dC.clip(upper=0)).ewm(alpha=1 / 14).mean())
macd = C_.ewm(span=12).mean() - C_.ewm(span=26).mean()
I_ = {'RSI14 > 50': rsi > 50, 'RSI14 < 50': rsi < 50, 'RSI14 < 30': rsi < 30, 'MACD > signal': macd > macd.ewm(span=9).mean(),
      'MACD < signal': macd < macd.ewm(span=9).mean(), '20d > 50d': C_.rolling(20).mean() > ma50}
G_.update({k: set(sess[v.shift(1).reindex(sess).fillna(True).astype(bool).values]) for k, v in I_.items()})   # previous close
add('base (mid)', (S4p, S4l))
for g in [None, *G_]:
    for dl, dte, roll in [(x, y, None) for x in (0.30, 0.50, 0.70) for y in (30, 60)] + [(x, 60, z) for x in (0.90, 0.95) for z in (None, 14, 21)]:
        for r_ in (0.25, 0.5, 1.0):
            add(f'call {dl:.2f}d {dte}DTE roll {roll or "monthly"} x{r_} {"if " + g if g else "always"}', (S4p + lcall(dl, dte, r_, roll, G_.get(g)), S4l))
'''
src = src[:a] + v + src[b:]
src = src.replace("ks = [nm for nm in G if 'take' in nm and 'held' not in nm]", "ks = [nm for nm in G if nm != 'wheel alone']")
src = src.replace("reports/stack_iter_check.txt", "reports/stack_call_regime.txt")  # both the realism table (w) and the checks (a)
exec(src)
