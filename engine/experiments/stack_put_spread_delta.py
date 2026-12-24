"""Put spread by delta (user: "we prefer using delta tho"), 2026-12-19: long 0.30/0.35/0.40 x short 0.08/0.12/0.16 |delta|, x1,
plus the 2/8% OTM spread with the median |delta| it actually bought. Copy of stack_put_spread_grid.py with only the variants changed.
Put spread grid (user: "put spread is interesting"), 2026-12-19: long 2/3/5% OTM x short 8/10/15% OTM at 1x, and 3/10% at
1.25x / 1.5x, same stack. Copy of stack_dcal3_protect.py below with only the variants changed.
Bigger protective put on wheel + held-shares put spread + weekly double calendar 3x, 2026-12-19 (user: "drawdown is high
can we add protective put"). Monthly 3% OTM put at 0.25 / 0.5 / 1.0 / 1.5 x equity notional, and the 3%/10% OTM put spread
at 1x / 2x; all-in, 1.25x stack, instant -10% / -20% gap loss on the worst day (gap logic of stack_dcal_size.py).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_put_spread_delta.py"""
src = open('engine/experiments/stack_realism.py').read()
legs = """G, CR = {}, {}
OB = ('\\n'.join(L_[93:125]).replace('pnl[d] -= c.ask * 100 * n', 'pnl[d] -= c.ask * 100 * n; HLOG.append((d, c.strike, c.expiration, n, c.delta))')
       .replace('c = c.iloc[(c.strike - (1 - otm) * S[d]).abs().argmin()]',  # otm > 1 = pick by |delta| = otm - 1
                'c = c.iloc[((c.delta.abs() - (otm - 1)).abs() if otm > 1 else (c.strike - (1 - otm) * S[d]).abs()).argmin()]'))
exec('\\n'.join(L_[:23]) + '\\n' + OB, HB)
HS = dict(HB); exec(OB.replace('.bid', '.BID').replace('.ask', '.bid').replace('.BID', '.ask'), HS)  # short leg: sold at the bid, marked / bought back at the ask
def put(otm, r, sg=1):
    H = HB if sg > 0 else HS
    H['HLOG'] = []
    p = H['overlay_b'](e, otm=otm, ratio=r, k=1e9); L = H['HLOG']; DLT.append(np.median([abs(z[4]) for z in L]))
    return sg * p, [(d, (min(L[i + 1][0], x) if i + 1 < len(L) else x), k, sg * n) for i, (d, k, x, n, _) in enumerate(L)]
DLT = []
V = {'wheel alone': 0 * e}
for lo, so in [(0.02, 0.08)] + [(1 + lo, 1 + so) for lo in (0.30, 0.35, 0.40) for so in (0.08, 0.12, 0.16)]:
    (p1, c1), (p2, c2) = put(lo, 1.0), put(so, 1.0, -1)
    nm = (f'{lo:.0%}/{so:.0%} OTM' if lo < 1 else f'{lo - 1:.2f}/{so - 1:.2f} delta') + ' spread x1'
    CR[nm] = c1 + c2; V[f'A+3D + {nm}'] = pA + 3 * pD + p1 + p2
O = t.bars.open"""
exec(src[src.index('import numpy'):].replace("O = t.bars.open", legs, 1)
     .replace("    out.append(f\"{nm:38s}", "    G[nm] = g3\n    out.append(f\"{nm:38s}", 1)
     .replace("reports/stack_realism.txt", "reports/stack_put_spread_delta.txt"))

W20 = []
bk = [(f, c, k, n, -1) for f, k, _, _, c, n in WP]
bk += [(a, b, sk, n, -1) for a, b, sk, lk, n in logA] + [(a, b, lk, n, 1) for a, b, sk, lk, n in logA if lk is not None]
def gap(g, m, withA, crash):
    worst, wd = 0.0, None
    for d in sess:
        S1 = S[d] * (1 - g)
        loss = g * e[d] if held[d] else 0.0
        for a, b, k, n, sg in (bk if withA else bk[:len(WP)]):
            if a <= d < b:
                loss -= sg * n * max(k - S1, 0)
        loss -= sum(n * 100 * max(k - S1, 0) for a, b, k, n in crash if a <= d < b)
        if loss / e[d] + m * 0.01 > worst:
            worst, wd = loss / e[d] + m * 0.01, d
    W20.append(wd)
    return worst
out = ["", f"{'variant':38s} {'1.25x stack all | IS | OOS, worst day':70s} {'-10% gap':>9s} {'-20% gap':>9s} {'-20% 1.25x':>11s}"]
for nm in G:
    r = G[nm].pct_change().fillna(0)
    g = (1 + 1.25 * r - 0.25 * (rate + 0.015 / 252)).cumprod()
    a = nm != 'wheel alone'
    cr = CR[nm.split(' + ', 1)[1]] if a else []
    g10, g20 = gap(0.10, 3 * a, a, cr), gap(0.20, 3 * a, a, cr)
    out.append(f"{nm:38s} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])} {(1.25 * r).min():6.1%} {-g10:9.1%} {-g20:9.1%} {-1.25 * g20:11.1%}")
out.append('worst -20% gap day per row: ' + ', '.join(f'{d:%Y-%m-%d}' for d in W20[1::2]))
out.append(f'2/8% OTM spread median |delta| bought: long {DLT[0]:.2f}, short {DLT[1]:.2f}')
open('engine/reports/stack_put_spread_delta.txt', 'a').write('\n'.join(out) + '\n')
print('\n'.join(out))
