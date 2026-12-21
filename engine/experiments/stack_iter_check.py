"""Checks on the 4x take profit before it goes live (user: "do it"), 2026-12-19. Same stack as stack_iter_go.py.
1 take profit k 3/4/5/6 x debit: k picked on IS (2020-23) by all-in Sharpe, then read on OOS (2024+);
2 held-shares put spread x0.5 / x1.5 with its assignment and cash need scaled too (stack_iter_go scaled only its P&L);
3 margin interest on the real debits: 3% calendar + ~2% put spread on share-held days (stack_realism charged 1.5%).
  shortcut: 2% put spread debit is a flat guess, not the logged debit;
4 1.25x without the shortcut: borrow (T-bill + 1.5%) only on share-held days, when the wheel's cash is spent; and the IBKR
  margin cushion after the worst -20% gap: equity left vs 25% maintenance on what is still held (QQQ at 1.25 x need).
Copy of stack_iter_go.py with only the variants and the checks changed.
Iteration on the best stack (user: "go"), 2026-12-19. Base: wheel + held-shares put spread + weekly double calendar 3x (short
0.15 delta, long ~30 DTE) + monthly 2/8% OTM put spread x1 re-bought after a +3% rally, both spread legs priced (spread() in
_stack_iter_helpers.py: fills at mid, or phi=1 at bid/ask; marks the same way; $0.65 a leg).
1 take profit on the put spread: close all when worth k x its debit (k 2 / 3 / 4), wait for the next buy, or re-buy at once (roll down);
2 double calendar internals: short |delta| 0.10 / 0.20 / 0.25, long leg 21 / 45 DTE;
3 held-shares put spread at 0.5x / 1.5x. shortcut: its P&L path scaled; assignment and margin modelled at 1x, gap scaled.
Copy of stack_put_spread_restrike.py with only the variants changed.
Put spread re-strike and expiry (user: "lets keep iterating"), 2026-12-19: 2/8% OTM spread x1, re-bought (closed at bid/ask, new
strikes) whenever QQQ closes 3/5/7% above the last buy's spot, besides the monthly buy; and 30 / 45 / 60 DTE bought monthly.
Copy of stack_put_spread_delta.py with only the variants changed.
Put spread by delta (user: "we prefer using delta tho"), 2026-12-19: long 0.30/0.35/0.40 x short 0.08/0.12/0.16 |delta|, x1,
plus the 2/8% OTM spread with the median |delta| it actually bought. Copy of stack_put_spread_grid.py with only the variants changed.
Put spread grid (user: "put spread is interesting"), 2026-12-19: long 2/3/5% OTM x short 8/10/15% OTM at 1x, and 3/10% at
1.25x / 1.5x, same stack. Copy of stack_dcal3_protect.py below with only the variants changed.
Bigger protective put on wheel + held-shares put spread + weekly double calendar 3x, 2026-12-19 (user: "drawdown is high
can we add protective put"). Monthly 3% OTM put at 0.25 / 0.5 / 1.0 / 1.5 x equity notional, and the 3%/10% OTM put spread
at 1x / 2x; all-in, 1.25x stack, instant -10% / -20% gap loss on the worst day (gap logic of stack_dcal_size.py).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_dcal3_protect.py"""
src = open('engine/experiments/stack_realism.py').read()
legs = """G, CR = {}, {}
exec('\\n'.join(L_[:23] + L_[91:123]).replace('pnl[d] -= c.ask * 100 * n', 'pnl[d] -= c.ask * 100 * n; HLOG.append((d, c.strike, c.expiration, n, c.delta))')
       .replace('c = c.iloc[(c.strike - (1 - otm) * S[d]).abs().argmin()]',  # otm > 1 = pick by |delta| = otm - 1
                'c = c.iloc[((c.delta.abs() - (otm - 1)).abs() if otm > 1 else (c.strike - (1 - otm) * S[d]).abs()).argmin()]'), HB)
def put(otm, r, sg=1):
    HB['HLOG'] = []
    p = HB['overlay_b'](e, otm=otm, ratio=r, k=1e9); L = HB['HLOG']; DLT.append(np.median([abs(z[4]) for z in L]))
    return sg * p, [(d, (min(L[i + 1][0], x) if i + 1 < len(L) else x), k, sg * n) for i, (d, k, x, n, _) in enumerate(L)]
DLT = []
exec(open('engine/experiments/_stack_iter_helpers.py').read())
allf = set(HB['first'])
def restrike(up):
    f, last = set(), None
    for d in sess:
        if d in allf or (last is not None and S[d] >= (1 + up) * S[last]):
            f.add(d); last = d
    return f
F3 = restrike(0.03)
D0 = calendar(0.15, 30)
DLT.append(float((D0 - pD).abs().max()))
V, AS, ND = {'wheel alone': 0 * e}, {}, {}
def add(nm, sp, D=None, a=1.0):
    p, L = sp
    CR[nm] = [(d, end, k1, n) for d, end, k1, k2, n in L] + [(d, end, k2, -n) for d, end, k1, k2, n in L]
    V[f'A+3D {nm}'] = a * pA + 3 * (D0 if D is None else D) + p; AS[nm] = a
base = spread(fr=F3)
add('base (mid)', base)
for k in (3, 4, 5, 6):
    add(f'take {k}x, wait', spread(fr=F3, k=k))
for a_ in (0.5, 1.5):
    add(f'take 4x held spread x{a_}', spread(fr=F3, k=4), a=a_)
O = t.bars.open"""
exec(src[src.index('import numpy'):].replace("O = t.bars.open", legs, 1)
     .replace("    out.append(f\"{nm:38s}", "    G[nm] = g3\n    out.append(f\"{nm:38s}", 1)
     .replace("reports/stack_realism.txt", "reports/stack_iter_check.txt")
     .replace("(sk - (lk or 0)) * n", "(sk - (lk or 0)) * n * SA")
     .replace("    adj = assign_adj(", "    SA = AS.get(nm.split(' ', 1)[1], 1.0)\n    adj = SA * assign_adj(")
     .replace("deb = (0.01 + 0.005) * held", "deb = (0.03 + 0.02) * held")
     .replace("    G[nm] = g3\n", "    G[nm] = g3; ND[nm] = nd\n"))

W20 = []
bk = [(f, c, k, n, -1) for f, k, _, _, c, n in WP]
bk += [(a, b, sk, n, -1) for a, b, sk, lk, n in logA] + [(a, b, lk, n, 1) for a, b, sk, lk, n in logA if lk is not None]
def gap(g, m, withA, crash, sa=1.0):
    worst, wd = 0.0, None
    for d in sess:
        S1 = S[d] * (1 - g)
        loss = g * e[d] if held[d] else 0.0
        for i, (a, b, k, n, sg) in enumerate(bk if withA else bk[:len(WP)]):
            if a <= d < b:
                loss -= sg * n * max(k - S1, 0) * (sa if i >= len(WP) else 1)
        loss -= sum(n * 100 * max(k - S1, 0) for a, b, k, n in crash if a <= d < b)
        if loss / e[d] + m * 0.01 > worst:
            worst, wd = loss / e[d] + m * 0.01, d
    W20.append(wd)
    return worst
out = ["", f"{'variant':38s} {'1.25x stack all | IS | OOS, worst day':70s} {'-10% gap':>9s} {'-20% gap':>9s} {'-20% 1.25x':>11s} {'1.25x held-days borrow':24s} {'after gap: equity / 25% maint':30s}"]
for nm in G:
    r = G[nm].pct_change().fillna(0)
    g = (1 + 1.25 * r - 0.25 * (rate + 0.015 / 252)).cumprod()
    a = nm != 'wheel alone'
    cr = CR[nm.split(' ', 1)[1]] if a else []
    sa = AS.get(nm.split(' ', 1)[1], 1.0) if a else 1.0
    g10, g20 = gap(0.10, 3 * a, a, cr, sa), gap(0.20, 3 * a, a, cr, sa)
    gh = (1 + 1.25 * r - 0.25 * held * (rate + 0.015 / 252)).cumprod()
    left, mt = 1 - 1.25 * g20, 0.25 * 1.25 * ND[nm][W20[-1]] * 0.8
    out.append(f"{nm:38s} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} {(1.25 * r).min():6.1%} {-g10:9.1%} {-g20:9.1%} {-1.25 * g20:11.1%} {fs(gh):24s} {left:6.1%} / {mt:5.1%}")
out.append('worst -20% gap day per row: ' + ', '.join(f'{d:%Y-%m-%d}' for d in W20[1::2]))
out.append(f'calendar rebuild check, max |calendar(0.15, 30) - pD| = {DLT[0]:.2f} $')
ks = [nm for nm in G if 'take' in nm and 'held' not in nm]
kb = max(ks, key=lambda nm: G[nm][IS].pct_change().mean() / G[nm][IS].pct_change().std())
out.append(f"walk-forward: best IS Sharpe = {kb}; OOS {fs(G[kb][OOS])} vs base OOS {fs(G['A+3D base (mid)'][OOS])}")
for nm in ks + ['A+3D base (mid)']:
    out.append(f"  {nm:30s} IS {fs(G[nm][IS])}  OOS {fs(G[nm][OOS])}")
open('engine/reports/stack_iter_check.txt', 'a').write('\n'.join(out) + '\n')
print('\n'.join(out))
