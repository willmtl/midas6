"""Follow-up of stack_new_techniques.py, 2026-12-19 (user: "do 1,2,3"):
1 weekly double calendar at 1-5x the 1% debit on wheel + held-shares put spread + quarter-size monthly 3% crash put, all-in;
2 instant -10% / -20% gap loss, % of equity, worst day, at 1.0x and 1.25x stack leverage;
3 calendar-only losing streaks: longest run of losing weeks, worst 4 / 13 weeks, sleeve drawdown, % of equity.
shortcut: gap = shares + wheel puts + held-shares put spread legs at intrinsic (gap20 logic) + the whole calendar debit lost
(size x 1% of equity, always counted) - crash put intrinsic (held from its buy to the next buy / expiry); leverage scales the loss.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_dcal_size.py"""
src = open('engine/experiments/stack_realism.py').read()
legs = """G = {}
HB['HLOG'] = []
exec('\\n'.join(L_[:23] + L_[93:125]).replace('pnl[d] -= c.ask * 100 * n', 'pnl[d] -= c.ask * 100 * n; HLOG.append((d, c.strike, c.expiration, n))'), HB)
overlay_b = HB['overlay_b']
pHq = overlay_b(e, otm=0.03, ratio=0.25, k=1e9)
V = {'wheel alone': 0 * e, 'A+D + quarter crash put': pA + pD + pHq}
V.update({f'A+D x{m} calendar + quarter crash put': pA + m * pD + pHq for m in (2, 3, 4, 5)})
O = t.bars.open"""
exec(src[src.index('import numpy'):].replace("O = t.bars.open", legs, 1)
     .replace("    out.append(f\"{nm:38s}", "    G[nm] = g3\n    out.append(f\"{nm:38s}", 1)
     .replace("reports/stack_realism.txt", "reports/stack_dcal_size.txt"))

HL = HB['HLOG']
crash = [(d, (min(HL[i + 1][0], x) if i + 1 < len(HL) else x), k, n) for i, (d, k, x, n) in enumerate(HL)]
bk = [(f, c, k, n, -1) for f, k, _, _, c, n in WP]
bk += [(a, b, sk, n, -1) for a, b, sk, lk, n in logA] + [(a, b, lk, n, 1) for a, b, sk, lk, n in logA if lk is not None]
def gap(g, m, withA=True, withH=True):
    """Worst-day instant loss at a gap of g, % of equity, with an m x 1% calendar debit lost."""
    worst = 0.0
    for d in sess:
        S1 = S[d] * (1 - g)
        loss = g * e[d] if held[d] else 0.0
        for a, b, k, n, sg in (bk if withA else bk[:len(WP)]):
            if a <= d < b:
                loss -= sg * n * max(k - S1, 0)
        if withH:
            loss -= sum(n * 100 * max(k - S1, 0) for a, b, k, n in crash if a <= d < b)
        worst = max(worst, loss / e[d] + m * 0.01)
    return worst
out = ["", "Instant gap loss, worst day, % of equity (x1.25 for the 1.25x stack):"]
out.append(f"{'variant':38s} {'-10% gap':>9s} {'-20% gap':>9s} {'-20% at 1.25x':>14s}")
for nm, w, m, h in (('wheel alone', False, 0, False), ('A+D + quarter crash put', True, 1, True),
                    *((f'A+D x{m} calendar + quarter crash put', True, m, True) for m in (2, 3, 4, 5))):
    g10, g20 = gap(0.10, m, w, h), gap(0.20, m, w, h)
    out.append(f"{nm:38s} {-g10:9.1%} {-g20:9.1%} {-1.25 * g20:14.1%}")
out += ["", "Whole stack levered 1.25x (all-in daily return x L minus (L-1) x T-bill+1.5%): all | IS | OOS, worst day"]
for nm in G:
    r = G[nm].pct_change().fillna(0)
    g = (1 + 1.25 * r - 0.25 * (rate + 0.015 / 252)).cumprod()
    out.append(f"{nm:38s} {fs(g)} | {fs(g[IS])} | {fs(g[OOS])}  {(1.25 * r).min():6.1%}")
out += ["", "Calendar alone at 1x (weekly P&L / wheel equity; scale by size), weeks:"]
wk = (pDd / e).resample('W-FRI').sum()
wk = wk[wk != 0]
runs, cur = [], 0
for v in wk:
    cur = cur + 1 if v < 0 else 0; runs.append(cur)
cum = wk.cumsum()
out.append(f"weeks {len(wk)}, losing {(wk < 0).mean():.0%}, mean {wk.mean():+.2%}, worst week {wk.min():+.2%}, longest losing run {max(runs)} weeks,"
           f" worst 4 weeks {wk.rolling(4).sum().min():+.2%}, worst 13 weeks {wk.rolling(13).sum().min():+.2%},"
           f" sleeve DD {(cum - cum.cummax().clip(lower=0)).min():+.2%}")
for y, v in wk.groupby(wk.index.year).sum().items():
    out.append(f"  {y}: {v:+.2%} (losing weeks {(wk[wk.index.year == y] < 0).mean():.0%})")
open('engine/reports/stack_dcal_size.txt', 'a').write('\n'.join(out) + '\n')
print('\n'.join(out))
