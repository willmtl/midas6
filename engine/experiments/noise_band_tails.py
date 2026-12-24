"""Noise-band momentum tails (follow-up to noise_band_paper.md / noise_band_topdays.md, 2026-12-24): does the lead survive without
its best days? Stand-alone: paper rule (hourly checks, 0.3 bp a side, Polygon QQQ 1m) and the mix stream (noise_band_QQQ.pkl,
1 bp a side, 1x 'r' and vol-targeted 'rv'): mean, median, trimmed 5/5, sum without top 5 / 10, worst day / month, by year, IS/OOS.
Mix: full mix (stack_gex_all.py) + 0.3 x stream, with the stream's top 5 / 10 / 20 days set to 0.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/noise_band_tails.py"""
import numpy as np
import pandas as pd
MYDOC = __doc__
s = open('engine/experiments/stack_gex_all.py').read()
exec(s[:s.index('out = [DOC')])
from engine.experiments.noise_band_perfect import frame, run
from engine.experiments.vwap_fade import bars1

sh = lambda x: x.mean() / x.std() * 252 ** .5 if len(x) > 20 and x.std() > 0 else np.nan


def tails(nm, r):
    r = r[r != 0]                                                 # traded days only
    lo, hi = r.quantile([.05, .95])
    m = r.groupby(r.index.to_period('M')).sum()
    wo = lambda k: r.drop(r.nlargest(k).index)
    y = r.groupby(r.index.year).agg(['sum', 'count', sh])
    y['sum'] *= 100
    return [f"{nm}: {len(r)} traded days, mean {r.mean() * 1e4:+.1f} bp, median {r.median() * 1e4:+.1f} bp, trimmed 5/5 "
            f"{r[(r >= lo) & (r <= hi)].mean() * 1e4:+.1f} bp, Sharpe {sh(r):.2f}",
            f"  sum {r.sum() * 100:+.1f}%, without top 5 {wo(5).sum() * 100:+.1f}% (Sh {sh(wo(5)):.2f}), without top 10 "
            f"{wo(10).sum() * 100:+.1f}% (Sh {sh(wo(10)):.2f}), without top 5% {r[r < hi].sum() * 100:+.1f}%",
            f"  best day {r.max() * 100:+.2f}% {r.idxmax().date()}, worst day {r.min() * 100:+.2f}% {r.idxmin().date()}, worst month "
            f"{m.min() * 100:+.2f}% {m.idxmin()}, best month {m.max() * 100:+.2f}% {m.idxmax()}, months positive {(m > 0).mean():.0%}",
            f"  IS 2020-23: sum {r[:'2023'].sum() * 100:+.1f}% Sh {sh(r[:'2023']):.2f} w/o top 5 {r[:'2023'].drop(r[:'2023'].nlargest(5).index).sum() * 100:+.1f}%"
            f" | OOS 2024+: sum {r['2024':].sum() * 100:+.1f}% Sh {sh(r['2024':]):.2f} w/o top 5 {r['2024':].drop(r['2024':].nlargest(5).index).sum() * 100:+.1f}%",
            "  by year (sum %, days, Sharpe): " + '; '.join(f"{i} {v['sum']:+.1f} {int(v['count'])} {v.iloc[2]:.2f}" for i, v in y.iterrows())]


F = frame(bars1('QQQ'))
pr = run(F, freq=60, cost=.3e-4)
pr.index = pd.to_datetime(pr.index)
D = pd.read_pickle('engine/reports/noise_band_QQQ.pkl')
D.index = pd.to_datetime(D.index)
out = [MYDOC.split('\n')[0]]
out += tails('paper rule, hourly, 0.3 bp', pr) + tails('mix stream 1x, 1 bp', D['r']) + tails('mix stream vol-target, 1 bp', D['rv'])
out.append(f"\nfull mix: all {fmt(M0[P])}  IS {fmt(M0[IS])}  OOS {fmt(M0[OOS])}   (CAGR/Sharpe/DD)")
for nm, src in (('vol-target 1 bp', D['rv']), ('1x 1 bp', D['r']), ('paper rule 0.3 bp', pr)):
    r = src.reindex(sess).fillna(0)
    for k in (0, 5, 10, 20):
        x = r.copy()
        x[r[P].nlargest(k).index] = 0                            # drop the stream's k best days inside the mix period
        m = mix(extra=.3 * x)
        out.append(f"+ 0.3 {nm}, top {k:>2} days removed: all {fmt(m[P])}  IS {fmt(m[IS])}  OOS {fmt(m[OOS])}")
print('\n'.join(out))
