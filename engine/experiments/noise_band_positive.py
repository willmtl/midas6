"""Noise-band momentum: can it be made positive in every period? (goal 2026-12-25; follow-up to noise_band_tails.md).
"Always positive" made measurable: positive every year and quarter, positive without its top 5% of days, IS and OOS.
Base = paper rule, hourly checks, 0.3 bp a side. Filters, parameters fixed from IS 2020-23 only:
  skip-big: skip the day after a prior-day |QQQ close-to-close| z-score (60-day std) above its IS 80% quantile (noise_band_skipbig.md);
  own-trend: trade only while the unfiltered rule's trailing 20 / 60-day sum is > 0 (strategy momentum);
  long-only / short-only (also long-only + skip-big, the user does not short); and the portfolio view: full mix + 0.3 x stream, share of positive months / quarters / years.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/noise_band_positive.py"""
import numpy as np
import pandas as pd
MYDOC = __doc__
s = open('engine/experiments/stack_gex_all.py').read()
exec(s[:s.index('out = [DOC')])
from engine import data
from engine.experiments.noise_band_perfect import frame, run
from engine.experiments.vwap_fade import bars1

sh = lambda x: x.mean() / x.std() * 252 ** .5 if len(x) > 20 and x.std() > 0 else np.nan


def rep(nm, r):
    """One line: Sharpe all / IS / OOS, sum, sum without top 5% days, worst / best quarter, negative years / quarters / months share."""
    t = r[r != 0]
    y, q, m = (r.groupby(r.index.to_period(f)).sum() for f in ('Y', 'Q', 'M'))
    cut = t.drop(t.nlargest(max(1, len(t) // 20)).index)
    return (f"{nm:<34} Sh {sh(r):+.2f} IS {sh(r[:'2023']):+.2f} OOS {sh(r['2024':]):+.2f} | sum {r.sum():+.0%} w/o top5% {cut.sum():+.0%} | "
            f"neg years {(y < 0).sum()}/{len(y)} quarters {(q < 0).sum()}/{len(q)} months {(m < 0).mean():.0%} | worst Q {q.min():+.1%} best Q {q.max():+.1%}")


F = frame(bars1('QQQ'))
pr = run(F, freq=60, cost=.3e-4)
pr.index = pd.to_datetime(pr.index)
c = data.bars('QQQ').close
c.index = pd.to_datetime(c.index).normalize()
z = (np.log(c).diff().abs() / np.log(c).diff().rolling(60).std()).shift()          # prior day's move, known at the open
z = z.reindex(pr.index)
big = z > z[:'2023'].quantile(.8)
out = [MYDOC.split('\n')[0], '', rep('base (paper rule, hourly, 0.3 bp)', pr), rep('skip day after big move (IS q80)', pr.where(~big, 0))]
for n in (20, 60):
    on = pr.rolling(n).sum().shift() > 0
    out.append(rep(f'own-trend {n}d > 0', pr.where(on, 0)))
    out.append(rep(f'skip-big + own-trend {n}d', pr.where(on & ~big, 0)))
for side in ('long', 'short'):
    out.append(rep(f'{side} only', run(F, freq=60, side=side, cost=.3e-4).set_axis(pr.index)))
lo = run(F, freq=60, side='long', cost=.3e-4).set_axis(pr.index)
out.append(rep('long only + skip-big', lo.where(~big, 0)))
out.append('\nby year, base | skip-big: ' + ' '.join(f"{y} {g.sum():+.1%}|{pr.where(~big, 0)[str(y)].sum():+.1%}" for y, g in pr.groupby(pr.index.year)))
out.append('negative quarters, base: ' + ' '.join(f"{p} {v:+.1%}" for p, v in pr.groupby(pr.index.to_period('Q')).sum().items() if v < 0))
out.append('\nportfolio view (mix period):')
for nm, x in (('mix alone', None), ('mix + 0.3 base', pr), ('mix + 0.3 skip-big', pr.where(~big, 0)), ('mix + 0.5 skip-big', pr.where(~big, 0)),
                ('mix + 0.3 long only', lo), ('mix + 0.3 long skip-big', lo.where(~big, 0)), ('mix + 0.5 long skip-big', lo.where(~big, 0))):
    w = .5 if '0.5' in nm else .3
    m = mix(extra=w * x.reindex(sess).fillna(0)) if x is not None else M0
    out.append(rep(nm, m[P]) + f" | {fmt(m[P])}")
print('\n'.join(out))
