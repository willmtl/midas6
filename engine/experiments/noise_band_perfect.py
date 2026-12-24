"""Noise-band intraday momentum on QQQ, perfecting pass (lead #20; first pass noise_band.py), 2026-12-24.
Realistic fills: the signal is the check bar's close, the fill is the NEXT 1-minute bar's open (the first pass filled at the
signal close), exit at the 15:59 bar close, cost per side 1 bp (sensitivity 0.5-3 bp).
Grid (432 variants): lookback 10/14/20 x band width 0.75/1/1.25/1.5 x sigma x check every 15/30/60 min (first check 10:00,
last 15:30) x trailing exit paper (max(UB, VWAP)) / band / VWAP / hold to close x both / long only / short only.
Picked on IS 2020-23 by the WORST in-sample Sharpe of the variant and its lookback / band-width neighbours (a plateau, not a peak);
OOS 2024+ read once. Then: tails without the top 5 days / top 10% of traded days, cost, vol-target sizing, 2017-19 5m pre-sample,
and the live stack ('A+3D take 4x, wait', engine/.cache/stack_equity.csv) + w x stream, w picked on IS.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/noise_band_perfect.py -> engine/reports/noise_band_perfect.txt"""
import itertools
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.vwap_fade import bars1

IS, OOS = slice('2020', '2023'), slice('2024', None)


def frame(b, sz=1):
    nb = 390 // sz
    m = (b.index.hour * 60 + b.index.minute - 570) // sz
    d = b.index.date
    piv = lambda col: pd.DataFrame({'d': d, 'm': m, 'x': b[col].values}).pivot(index='d', columns='m', values='x')
    C, O1, V = piv('close').ffill(axis=1), piv('open'), piv('vwap').ffill(axis=1)
    O1 = O1.fillna(C.shift(1, axis=1))                     # missing minute: its open = prior close
    full = C.notna().all(axis=1) & (C.shape[1] == nb)
    C, O1, V = C[full], O1[full], V[full]
    O = O1[0]
    pc = C[nb - 1].shift(1)
    ok = ~((O / pc - 1).abs() > .25) & pc.notna()           # unadjusted bars: skip split days
    return dict(C=C, O1=O1, V=V, O=O, pc=pc, ok=ok, sz=sz, nb=nb, bh=C[nb - 1] / pc - 1)


def run(F, look=14, mult=1., freq=30, exit='paper', side='both', fill='next', cost=1e-4, log=None):
    """log: a list that gets (day row, fill minute, +1 buy / -1 sell) for every side traded, the close exit as minute nb."""
    C, O1, V, O, pc, sz, nb = (F[k] for k in ('C', 'O1', 'V', 'O', 'pc', 'sz', 'nb'))
    sig = (C.div(O, axis=0) - 1).abs().rolling(look).mean().shift(1).values * mult
    ub = (1 + sig) * np.maximum(O, pc).values[:, None]
    lb = (1 - sig) * np.minimum(O, pc).values[:, None]
    c, v = C.values, V.values
    px_fill = O1.values[:, 1:] if fill == 'next' else c
    exl = {'paper': np.maximum(ub, v), 'band': ub, 'vwap': v, 'hold': np.full_like(c, -np.inf)}[exit]
    exs = {'paper': np.minimum(lb, v), 'band': lb, 'vwap': v, 'hold': np.full_like(c, np.inf)}[exit]
    n = len(c)
    pos, px, r = np.zeros(n), np.ones(n), np.zeros(n)
    for k in range(30 // sz - 1, 360 // sz, freq // sz):
        f = px_fill[:, k]
        ex = (pos == 1) & (c[:, k] < exl[:, k]) | (pos == -1) & (c[:, k] > exs[:, k])
        r[ex] += pos[ex] * (f[ex] / px[ex] - 1) - cost
        if log is not None:
            log += [(i, k + 1, -pos[i]) for i in np.flatnonzero(ex)]
        pos[ex] = 0
        el = (pos == 0) & (c[:, k] > ub[:, k]) & (side != 'short')
        es = (pos == 0) & (c[:, k] < lb[:, k]) & (side != 'long')
        pos[el], pos[es] = 1, -1
        if log is not None:
            log += [(i, k + 1, pos[i]) for i in np.flatnonzero(el | es)]
        px[el | es] = f[el | es]
        r[el | es] -= cost
    r += np.where(pos != 0, pos * (c[:, nb - 1] / px - 1) - cost, 0)
    if log is not None:
        log += [(i, nb, -pos[i]) for i in np.flatnonzero(pos)]
    s = pd.Series(r, pd.to_datetime(C.index))
    s = s[F['ok'].values & ~np.isnan(sig[:, 0])]
    return s


def vt(r, F, cap=4):   # the paper's sizing: 2% daily vol target on the 14-day close-to-close vol, max cap x
    bh = F['bh'].copy(); bh.index = pd.to_datetime(bh.index)
    vol = bh.rolling(14).std().shift(1).reindex(r.index)
    return r * np.minimum(cap, .02 / vol).fillna(1)


sh = lambda x: x.mean() / x.std() * 252 ** .5 if len(x) > 20 and x.std() > 0 else np.nan


def st(x):
    if len(x) < 20:
        return 'n/a'
    eq = (1 + x).cumprod()
    return f"{eq.iloc[-1] ** (252 / len(x)) - 1:+.1%} / {sh(x):+.2f} / {(eq / eq.cummax() - 1).min():+.1%}"


def tails(x):
    t = x[x != 0]
    top5, top10 = t.nlargest(5).index, t.nlargest(max(1, len(t) // 10)).index
    return (f"traded {len(t)} days, win {(t > 0).mean():.0%}, median {t.median() * 1e4:+.1f}bp | without top 5 days "
            f"{st(x.drop(top5))} | without top 10% ({len(top10)}) {st(x.drop(top10))} | top 10% sum {t[top10].sum():+.1%}, "
            f"rest {t.drop(top10).sum():+.1%}")


if __name__ == '__main__':
    out = [__doc__.split('\n')[0], 'Numbers: CAGR / Sharpe / maxDD; all | IS 2020-23 | OOS 2024+.']
    F = frame(bars1('QQQ'))
    looks, mults = (10, 14, 20), (.75, 1., 1.25, 1.5)
    grid = list(itertools.product(looks, mults, (15, 30, 60), ('paper', 'band', 'vwap', 'hold'), ('both', 'long', 'short')))
    res = {g: run(F, *g) for g in grid}
    shIS = {g: sh(r[IS]) for g, r in res.items()}
    def plateau(g):
        li, mi = looks.index(g[0]), mults.index(g[1])
        nbr = [(looks[a], mults[b]) + g[2:] for a in range(max(0, li - 1), min(3, li + 2)) for b in range(max(0, mi - 1), min(4, mi + 2))]
        return min(shIS[n] for n in nbr)
    pl = {g: plateau(g) for g in grid}
    base = ('paper rules, signal-close fill (first pass)', run(F, fill='close'))
    paper_next = ('paper rules, next-minute fill', res[(14, 1., 30, 'paper', 'both')])
    out.append(f"\n{base[0]}: {st(base[1])} | {st(base[1][IS])} | {st(base[1][OOS])}")
    out.append(f"{paper_next[0]}: {st(paper_next[1])} | {st(paper_next[1][IS])} | {st(paper_next[1][OOS])}")
    out.append(f"\nGrid {len(grid)} variants, next-minute fill, 1 bp. Share with IS Sharpe > 0: {np.mean([v > 0 for v in shIS.values()]):.0%}; "
               f"OOS Sharpe > 0: {np.mean([sh(r[OOS]) > 0 for r in res.values()]):.0%}")
    out.append("Top 12 by IS plateau (min IS Sharpe over lookback/band neighbours): look mult freq exit side | plateau | IS | OOS Sharpe")
    for g in sorted(grid, key=pl.get, reverse=True)[:12]:
        out.append(f"  {g} | {pl[g]:+.2f} | {shIS[g]:+.2f} | {sh(res[g][OOS]):+.2f}")
    out.append("Top 5 by raw IS Sharpe (peak): " + '; '.join(f"{g} IS {shIS[g]:+.2f} OOS {sh(res[g][OOS]):+.2f}"
                                                         for g in sorted(grid, key=shIS.get, reverse=True)[:5]))
    for dim, i, vals in (('check every', 2, (15, 30, 60)), ('exit', 3, ('paper', 'band', 'vwap', 'hold')), ('side', 4, ('both', 'long', 'short')),
                         ('band width', 1, mults), ('lookback', 0, looks)):
        out.append(f"Median over the grid by {dim}: " + ', '.join(
            f"{v} IS {np.median([shIS[g] for g in grid if g[i] == v]):+.2f} OOS {np.median([sh(res[g][OOS]) for g in grid if g[i] == v]):+.2f}" for v in vals))
    best = max(grid, key=pl.get)
    r = res[best]
    out.append(f"\nPICK {best}: {st(r)} | {st(r[IS])} | {st(r[OOS])}")
    for lab, x in (('all', r), ('IS', r[IS]), ('OOS', r[OOS])):
        out.append(f"  tails {lab}: {tails(x)}")
    out.append("  by year: " + ' '.join(f"{y} {g.sum():+.1%}" for y, g in r.groupby(r.index.year)))
    for cost in (.00005, .0002, .0003):
        x = run(F, *best, cost=cost)
        out.append(f"  cost {cost * 1e4:.1f} bp: {st(x)} | {st(x[IS])} | {st(x[OOS])}")
    for cap in (2, 4):
        x = vt(r, F, cap)
        out.append(f"  vol target 2%, max {cap}x: {st(x)} | {st(x[IS])} | {st(x[OOS])}")
    days = pd.bdate_range('2017-01-03', '2019-12-31')
    b5 = pd.concat([x for x in (data.bars_5m('QQQ', d.date()) for d in days) if len(x)])
    b5['vwap'] = (b5.close * b5.volume).groupby(b5.index.date).cumsum() / b5.volume.groupby(b5.index.date).cumsum()
    F5 = frame(b5, 5)
    for lab, g in (('PICK', best), ('paper', (14, 1., 30, 'paper', 'both'))):
        x = run(F5, *g)
        out.append(f"  pre-sample 2017-19, 5m bars, next-bar fill, {lab}: {st(x)}; by year " + ' '.join(f"{y} {s.sum():+.1%}" for y, s in x.groupby(x.index.year))
                   + f"; without top 10%: {st(x.drop(x[x != 0].nlargest(max(1, (x != 0).sum() // 10)).index))}")

    stack = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait'].pct_change().dropna()
    out.append(f"\nLive stack (wheel + bull put + 3 weekly double calendars + monthly put spread, take 4x): {st(stack)} | {st(stack[IS])} | {st(stack[OOS])}")
    for lab, x in (('PICK 1x', r), ('PICK vol target max 4x', vt(r, F, 4)), ('paper next-minute 1x', paper_next[1]), ('first-pass fill 1x', base[1])):
        x = x.reindex(stack.index).fillna(0)
        lo = stack <= stack.quantile(.01)
        out.append(f"{lab}: corr with stack {x.corr(stack):+.2f}; on the stack's worst 1% days {x[lo].mean() * 1e4:+.0f}bp")
        for w in (.1, .2, .3, .5, 1.):
            m = stack + w * x
            out.append(f"  + {w:.1f}: {st(m)} | {st(m[IS])} | {st(m[OOS])}")
    print('\n'.join(out))
    open('engine/reports/noise_band_perfect.txt', 'w').write('\n'.join(out) + '\n')
