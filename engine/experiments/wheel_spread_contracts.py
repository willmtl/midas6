"""Held-no-option-day bull put 0.10/0.02 on the live wheel, tradable sizing: whole contracts (floor), max loss per spread
capped at X% of equity (width x shares; width from the same day's pick, known at entry), and buying power shared with the
wheel's shares (Reg T: 1x shares fully paid leaves ~50% of equity as margin for the spread width)."""
import numpy as np
s = open('engine/experiments/wheel_all_leads.py').read()
exec(s.split('pA = ')[0])
legs = (('P', 0.10, -1), ('P', 0.02, 1))
run = lambda k: W.path(W.HN, k=k, legs=legs, fee=0.65, slip=0.25)[0]
g = run(2); L = list(W.LOG)
wid = {d: (sk - lk) / W.S[d] for d, _, sk, lk, _ in L}
ml = np.array([(sk - lk) * n / e[d] for d, _, sk, lk, n in L])
print(f"spreads {len(L)}; width {np.mean(list(wid.values())):.2%} of spot (max {max(wid.values()):.2%}); "
      f"max loss x2 = {np.median(ml):.0%} of equity median, {ml.max():.0%} max; contracts median {np.median([n for *_, n in L]) / 100:.1f}")
whole = lambda k: (lambda d: np.floor(k * e[d] / W.S[d] / 100) * 100 * W.S[d] / e[d])
capped = lambda cap: (lambda d: min(2, cap / wid.get(d, np.inf)))
both = lambda cap: (lambda d: np.floor(min(2, cap / wid.get(d, np.inf)) * e[d] / W.S[d] / 100) * 100 * W.S[d] / e[d])
for name, k in [('fractional x2', 2), ('whole x2', whole(2))] + [(f'max loss {c:.0%} eq, whole', both(c)) for c in (0.05, 0.10, 0.15, 0.25)] + \
               [(f'max loss {c:.0%} eq, fractional', capped(c)) for c in (0.10,)]:
    g = e + run(k) - e
    mx = max(((sk - lk) * n / e[d] for d, _, sk, lk, n in W.LOG), default=0)
    print(f"  {name:26s} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} | edge {edge(g, 'all'):+6.2f} {edge(g[IS], 'is'):+6.2f} {edge(g[OOS], 'oos'):+6.2f} "
          f"| worst-case loss {mx:.0%} eq, fits 50% BP: {mx <= 0.5}", flush=True)
