"""Noise-band intraday momentum, exploration pass (lead #20; perfecting pass noise_band_perfect.py), 2026-12-24.
1. Cost realism: per-day Abdi-Ranaldo spread from 1m bars, the 1-cent tick floor, the fill minute's high-low range; break-even cost
   per side by year (gross P&L / sides traded).
2. Variants that trade less (96, lookback 14, both sides): band 1 / 1.25 / 1.5 / 2 sigma x checks every 30 / 60 min x exit paper /
   VWAP / hold to close x max one entry per day (no re-entry) or unlimited x skip low-vol days (band sigma below its 250-day median)
   or not. Picked on IS 2020-23 by the worst IS Sharpe over the band-width neighbours; OOS 2024+ read once.
3. Paper rules and the pick on SPY and IWM (1m bars 2020-2026-11).
4. Tails: without the top 5 days / top 10% of traded days, by year.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/noise_band_explore.py -> engine/reports/noise_band_explore.txt"""
import itertools
import numpy as np
import pandas as pd
from engine.experiments.vwap_fade import bars1
from engine.experiments.noise_band_perfect import frame, st, tails, sh, IS, OOS


def run2(F, mult=1., freq=30, exit='paper', once=False, lowvol=False, cost=1e-4, look=14):
    """noise_band_perfect.run (next-minute fill, both sides) + max one entry per day and a low-vol-day skip; returns (P&L, sides)."""
    C, O1, V, O, pc, sz, nb = (F[k] for k in ('C', 'O1', 'V', 'O', 'pc', 'sz', 'nb'))
    sig0 = (C.div(O, axis=0) - 1).abs().rolling(look).mean().shift(1)
    lv = (sig0[180] < sig0[180].rolling(250, min_periods=120).median()).values if lowvol else np.zeros(len(C), bool)
    sig = sig0.values * mult
    ub = (1 + sig) * np.maximum(O, pc).values[:, None]
    lb = (1 - sig) * np.minimum(O, pc).values[:, None]
    c, v, fl = C.values, V.values, O1.values[:, 1:]
    exl = {'paper': np.maximum(ub, v), 'vwap': v, 'hold': np.full_like(c, -np.inf)}[exit]
    exs = {'paper': np.minimum(lb, v), 'vwap': v, 'hold': np.full_like(c, np.inf)}[exit]
    n = len(c)
    pos, px, r, sides, used = np.zeros(n), np.ones(n), np.zeros(n), np.zeros(n), np.zeros(n, bool)
    for k in range(29, 360, freq):
        f = fl[:, k]
        ex = (pos == 1) & (c[:, k] < exl[:, k]) | (pos == -1) & (c[:, k] > exs[:, k])
        r[ex] += pos[ex] * (f[ex] / px[ex] - 1) - cost
        sides[ex] += 1
        pos[ex] = 0
        free = (pos == 0) & ~lv & ~(used & once)
        el, es = free & (c[:, k] > ub[:, k]), free & (c[:, k] < lb[:, k])
        pos[el], pos[es] = 1, -1
        px[el | es] = f[el | es]
        r[el | es] -= cost
        sides[el | es] += 1
        used |= el | es
    op = pos != 0
    r += np.where(op, pos * (c[:, nb - 1] / px - 1) - cost, 0)
    sides += op
    keep = F['ok'].values & ~np.isnan(sig[:, 0])
    idx = pd.to_datetime(C.index)[keep]
    return pd.Series(r[keep], idx), pd.Series(sides[keep], idx)


def breakeven(F, g):
    r0, s = run2(F, *g, cost=0)
    by = pd.DataFrame({'r': r0, 's': s}).groupby(r0.index.year).sum()
    return ' '.join(f"{y} {row.r / row.s * 1e4:+.1f}bp" for y, row in by.iterrows()), f"{r0.sum() / s.sum() * 1e4:+.2f}bp", s


def spread(b):
    """Per-day medians in bp: Abdi-Ranaldo full spread (1m bars), 1-cent tick / price, 1m high-low / close."""
    lh, ll, lc = np.log(b.high), np.log(b.low), np.log(b.close)
    eta = (lh + ll) / 2
    d = b.index.date
    nxt = eta.groupby(d).shift(-1)
    ar = (4 * ((lc - eta) * (lc - nxt))).groupby(d).mean().clip(lower=0) ** .5 * 1e4
    tick = (.01 / b.close).groupby(d).median() * 1e4
    hl = ((b.high - b.low) / b.close).groupby(d).median() * 1e4
    out = pd.DataFrame({'AR': ar, 'tick': tick, 'hl1m': hl})
    out.index = pd.to_datetime(out.index)
    return out


def line(lab, x):
    return f"{lab}: {st(x)} | {st(x[IS])} | {st(x[OOS])}"


if __name__ == '__main__':
    out = [__doc__.split('\n')[0], 'Numbers: CAGR / Sharpe / maxDD; all | IS 2020-23 | OOS 2024+. Next-minute fill, both sides, lookback 14.']
    B = {tk: bars1(tk) for tk in ('QQQ', 'SPY', 'IWM')}
    Fs = {tk: frame(b) for tk, b in B.items()}
    F = Fs['QQQ']
    paper = (1., 30, 'paper', False, False)

    out.append('\n## 1. Cost realism (per-day medians by year, bp)')
    for tk in B:
        sp = spread(B[tk]).groupby(lambda t: t.year).median()
        out.append(f"{tk}: " + ' '.join(f"{y} AR {r.AR:.2f} tick {r.tick:.2f} hl1m {r.hl1m:.2f}" for y, r in sp.iterrows()))
    by, tot, s = breakeven(F, paper)
    out.append(f"QQQ paper rules break-even cost per side: {tot} overall | by year {by} | sides per traded day {s[s > 0].mean():.2f}, traded days {(s > 0).mean():.0%}")
    for cst in (0, .5e-4, 1e-4, 2e-4):
        out.append('  ' + line(f"paper rules, {cst * 1e4:.1f} bp/side", run2(F, *paper, cost=cst)[0]))
    # signal-close fill vs next-minute fill (gross) to size the fill-timing slippage per side
    from engine.experiments.noise_band_perfect import run
    rclose, rnext = run(F, fill='close', cost=0), run(F, fill='next', cost=0)
    out.append(f"  gross signal-close vs next-minute fill: sum {rclose.sum():+.1%} vs {rnext.sum():+.1%}; per side "
               f"{(rclose.sum() - rnext.sum()) / s.sum() * 1e4:+.2f}bp of slippage from waiting one minute")

    out.append('\n## 2. Variants that trade less (96), 1 bp/side')
    mults = (1., 1.25, 1.5, 2.)
    grid = list(itertools.product(mults, (30, 60), ('paper', 'vwap', 'hold'), (False, True), (False, True)))
    res = {g: run2(F, *g) for g in grid}
    shIS = {g: sh(res[g][0][IS]) for g in grid}
    shO = {g: sh(res[g][0][OOS]) for g in grid}
    def plateau(g):
        i = mults.index(g[0])
        return min(shIS[(m,) + g[1:]] for m in mults[max(0, i - 1):i + 2])
    pl = {g: plateau(g) for g in grid}
    out.append(f"IS Sharpe > 0: {np.mean([v > 0 for v in shIS.values()]):.0%}; OOS > 0: {np.mean([v > 0 for v in shO.values()]):.0%}")
    out.append("Top 10 by IS plateau: (band, freq, exit, once, skip low vol) | plateau | IS | OOS | sides/yr")
    for g in sorted(grid, key=pl.get, reverse=True)[:10]:
        out.append(f"  {g} | {pl[g]:+.2f} | {shIS[g]:+.2f} | {shO[g]:+.2f} | {res[g][1].sum() / len(res[g][1]) * 252:.0f}")
    for dim, i, vals in (('band', 0, mults), ('check every', 1, (30, 60)), ('exit', 2, ('paper', 'vwap', 'hold')),
                         ('once per day', 3, (False, True)), ('skip low vol', 4, (False, True))):
        out.append(f"Median by {dim}: " + ', '.join(
            f"{v} IS {np.median([shIS[g] for g in grid if g[i] == v]):+.2f} OOS {np.median([shO[g] for g in grid if g[i] == v]):+.2f} "
            f"sides/yr {np.median([res[g][1].sum() / len(res[g][1]) * 252 for g in grid if g[i] == v]):.0f}" for v in vals))
    best = max(grid, key=pl.get)
    out.append(f"\nPAPER {paper}: sides/yr {res[paper][1].sum() / len(res[paper][1]) * 252:.0f}")
    out.append(f"PICK {best}: sides/yr {res[best][1].sum() / len(res[best][1]) * 252:.0f}")
    for lab, g in (('paper', paper), ('pick', best)):
        by, tot, _ = breakeven(F, g)
        out.append(f"{lab} break-even per side {tot} | {by}")
        for cst in (.5e-4, 1e-4, 2e-4, 3e-4):
            out.append('  ' + line(f"{lab} {cst * 1e4:.1f} bp", run2(F, *g, cost=cst)[0]))

    out.append('\n## 3. SPY and IWM (same rules, 1 bp/side)')
    for tk in ('SPY', 'IWM'):
        for lab, g in (('paper', paper), ('pick', best)):
            out.append(line(f"{tk} {lab}", run2(Fs[tk], *g)[0]) + f" | break-even {breakeven(Fs[tk], g)[1]}")

    out.append('\n## 4. Tails (1 bp/side)')
    for lab, g in (('paper', paper), ('pick', best)):
        r = res[g][0]
        for p, x in (('all', r), ('IS', r[IS]), ('OOS', r[OOS])):
            out.append(f"{lab} {p}: {tails(x)}")
        out.append(f"{lab} by year: " + ' '.join(f"{y} {x.sum():+.1%} (Sh {sh(x):+.2f})" for y, x in r.groupby(r.index.year)))
    txt = '\n'.join(out)
    print(txt)
    open('engine/reports/noise_band_explore.txt', 'w').write(txt + '\n')
