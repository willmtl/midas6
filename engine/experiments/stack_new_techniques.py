"""New add-ons on wheel + held-shares put spread + weekly double calendar, stack realism all-in, 2026-12-19
(user: "lets find new techniques we can add"). Untested before: bigger weekly double calendar (2x / 3x the 1% debit),
crash put spread (buy 3% OTM, sell 10% OTM, same monthly expiry) at half and full size, then the whole stack levered.
shortcut: calendar size = pD scaled; the short 10% leg uses overlay_b's ask-side cost (fills at bid would be worse,
mid better); stack leverage = L x all-in daily return - (L-1) x (T-bill + 1.5%), assignment / margin not re-run at L.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_new_techniques.py"""
src = open('engine/experiments/stack_realism.py').read()
legs = """G = {}
pHq = overlay_b(e, otm=0.03, ratio=0.25, k=1e9)
spr = lambda r: overlay_b(e, otm=0.03, ratio=r, k=1e9) - overlay_b(e, otm=0.10, ratio=r, k=1e9)
V = {'wheel alone': 0 * e, 'A+D': pA + pD, 'A+D + quarter crash put': pA + pD + pHq,
     'A+D x2 calendar + quarter crash put': pA + 2 * pD + pHq, 'A+D x3 calendar + quarter crash put': pA + 3 * pD + pHq,
     'A+D + crash put spread half': pA + pD + spr(0.5), 'A+D + crash put spread full': pA + pD + spr(1.0)}
O = t.bars.open"""
exec(src[src.index('import numpy'):].replace("O = t.bars.open", legs, 1)
     .replace("    out.append(f\"{nm:38s}", "    G[nm] = g3\n    out.append(f\"{nm:38s}", 1)
     .replace("reports/stack_realism.txt", "reports/stack_new_techniques.txt"))
out = ["", "Whole stack levered (all-in daily return x L minus (L-1) x T-bill+1.5%): all | IS | OOS, worst day"]
for nm in ('wheel alone', 'A+D + quarter crash put', 'A+D x2 calendar + quarter crash put', 'A+D + crash put spread full'):
    r = G[nm].pct_change().fillna(0)
    for L in (1.25, 1.5):
        g = (1 + L * r - (L - 1) * (rate + 0.015 / 252)).cumprod()
        out.append(f"{nm:38s} {L:4.2f}x  {fs(g)} | {fs(g[IS])} | {fs(g[OOS])}  {(L * r).min():6.1%}")
open('engine/reports/stack_new_techniques.txt', 'a').write('\n'.join(out) + '\n')
print('\n'.join(out))
