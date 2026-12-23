"""Does the opening weekend move the studio's stock? Same design as the brand search study (docs/brand_search_research.md).
Events: wide openings (>= 600 theaters) on Box Office Mojo weekend charts (boxoffice_fetch.py), owner = parent company of
the distributor as of the weekend (map below, from public deal dates). One event per ticker and weekend (its biggest opening).
Surprise proxy (no historical tracking): residual of log(opening) on log(theaters) + year, fit on openings before 2016 only;
the theater count is set from the studio's expectations before Friday.
Windows vs SPY: reaction = Thursday close -> first session after Sunday close (not tradable: grosses come out over the weekend,
Thursday previews on Friday morning); open->close of that session (tradable after the Sunday estimates); drift = that close
-> +5/20/60 sessions (tradable). Baseline: the same tickers on every weekend they own a studio.
Exhibitors (IMAX, CNK, AMC, MCS): weekend overall gross vs the same week a year before (2020-03..2022-06 dropped: Covid).
Periods: before 2016 (in-sample), 2016+ (out-of-sample).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/boxoffice_stocks.py"""
import io
import re

import numpy as np
import pandas as pd

from engine import data

DIR = 'engine/.cache/boxoffice/'
F = pd.read_parquet(DIR + 'films.parquet')
W = pd.read_parquet(DIR + 'weekends.parquet')
F = F.merge(W[['year', 'week', 'friday', 'long']], on=['year', 'week'])

# (distributor regex, [(owned until, ticker)]); None = not public / no price series
D = pd.Timestamp
OWNERS = [
    (r'Buena Vista|Walt Disney|Touchstone|Hollywood Pictures', [(D('2100'), 'DIS')]),
    (r'Dimension', [(D('2005-10-01'), 'DIS'), (D('2100'), None)]),   # Weinstein after
    (r'Miramax', [(D('2010-12-03'), 'DIS'), (D('2100'), None)]),
    (r'Twentieth Century|20th Century|Searchlight', [(D('2019-03-20'), 'TFCFA'), (D('2100'), 'DIS')]),
    (r'Warner|New Line|Picturehouse', [(D('2018-06-15'), 'TWX'), (D('2022-04-09'), 'T'), (D('2100'), 'WBD')]),
    (r'Universal|Focus Features|Rogue|Gramercy', [(D('2004-05-12'), None), (D('2011-01-29'), 'GE'), (D('2100'), 'CMCSA')]),
    (r'Paramount', [(D('2005-12-05'), 'VIAC'), (D('2019-12-05'), 'VIAB'), (D('2100'), 'PSKY')]),
    (r'Sony|Columbia|TriStar|Screen Gems', [(D('2021-04-01'), 'SNE'), (D('2100'), 'SONY')]),
    (r'Lions ?[Gg]ate|Summit', [(D('2025-05-07'), 'LGF-A'), (D('2100'), 'LION')]),
]


def owner(dist, day):
    for rx, hist in OWNERS:
        if re.search(rx, str(dist)):
            if 'Summit' in dist and day < D('2012-01-13'):   # Lionsgate bought Summit 2012-01-13
                return None
            return next(t for until, t in hist if day < until)
    return None


op = F[(F['weeks'] == 1) & (F['theaters'] >= 600) & (F['gross'] > 0)].copy()
op['ticker'] = [owner(d, f) for d, f in zip(op['distributor'], op['friday'])]
# surprise proxy, fit on openings before 2016 only
X = lambda d: np.column_stack([np.ones(len(d)), np.log(d['theaters']), d['year'] - 2000])
fit = op[op['year'] < 2016]
beta = np.linalg.lstsq(X(fit), np.log(fit['gross']), rcond=None)[0]
op['surprise'] = np.log(op['gross']) - X(op) @ beta
op['top'] = op.groupby(['year', 'week'])['gross'].rank(ascending=False) == 1   # biggest opening of the weekend

BARS = {}


def bars(t):
    if t not in BARS:
        b = data.bars(t, start='2000-01-01')
        BARS[t] = b if len(b) else None
    return BARS[t]


spy = bars('SPY')


def windows(t, friday):
    """Excess returns vs SPY around the weekend; None when the series has a gap/bad print (as broken() in the brand study)."""
    b = bars(t)
    if b is None:
        return None
    i0 = b.index.searchsorted(friday) - 1                      # Thursday (last session before Friday)
    i1 = b.index.searchsorted(friday + pd.Timedelta(days=3))   # first session after Sunday
    if i0 < 0 or i1 >= len(b) or (b.index[i1] - b.index[i0]).days > 6:
        return None
    a, s = b['adj_close'], spy['adj_close'].reindex(b.index)
    seg = a.iloc[i0:i1 + 61]
    r = seg.pct_change().abs().max()
    if r > 4 or (seg.index.to_series().diff().dt.days.max() or 0) > 30:
        return None
    out = {'reaction': a.iloc[i1] / a.iloc[i0] - s.iloc[i1] / s.iloc[i0],
           'mon_oc': b['close'].iloc[i1] / b['open'].iloc[i1] - spy['close'].get(b.index[i1], np.nan) / spy['open'].get(b.index[i1], np.nan)}
    for h in (5, 20, 60):
        out[f'drift{h}'] = a.iloc[i1 + h] / a.iloc[i1] - s.iloc[i1 + h] / s.iloc[i1] if i1 + h < len(b) else np.nan
    return out


ev = op[op['ticker'].notna()].sort_values('gross').groupby(['ticker', 'friday']).tail(1)
E = pd.DataFrame([{**r._asdict(), **w} for r in ev.itertuples(index=False) if (w := windows(r.ticker, r.friday))])
E = E.drop(columns=['Index'], errors='ignore')
E['period'] = np.where(E['friday'] < '2016-01-01', 'before 2016', '2016+')

# baseline: same tickers on every weekend they owned a studio (inside their first..last event)
base = []
for t, g in E.groupby('ticker'):
    for f in W['friday'][(W['friday'] >= g['friday'].min()) & (W['friday'] <= g['friday'].max())]:
        if (w := windows(t, f)):
            base.append({'ticker': t, 'friday': f, **w})
B = pd.DataFrame(base)
B['period'] = np.where(B['friday'] < '2016-01-01', 'before 2016', '2016+')

COLS = ['reaction', 'mon_oc', 'drift5', 'drift20', 'drift60']


def stats(x):
    x = x.dropna()
    if len(x) < 10:
        return pd.Series({'n': len(x)})
    lo, hi = x.quantile([.01, .99])
    return pd.Series({'n': len(x), 'median': x.median() * 100, 'mean': x.mean() * 100,
                      'mean_trim1%': x[(x >= lo) & (x <= hi)].mean() * 100, 'win%': (x > 0).mean() * 100,
                      '<=-5%': (x <= -.05).mean() * 100, '>=+5%': (x >= .05).mean() * 100})


out = io.StringIO()
p = lambda *a: print(*a, file=out)
pd.set_option('display.width', 250, 'display.max_rows', 500, 'display.max_colwidth', 40)
p(f'{len(op)} wide openings, {op["ticker"].notna().sum()} with a public owner; {len(E)} ticker-weekend events, '
  f'{E["friday"].min().date()} .. {E["friday"].max().date()}; surprise fit beta (const, log theaters, year) {np.round(beta, 3)}')
p(op.groupby(op['ticker'].fillna('(none)'))['gross'].agg(['count', 'sum']).sort_values('sum', ascending=False).to_string(), '\n')

E['surprise q'] = pd.qcut(E['surprise'], 5, labels=['Q1 flop', 'Q2', 'Q3', 'Q4', 'Q5 hit'])
groups = {'baseline (same names, all weekends)': B, 'all events': E, '#1 opening of the weekend': E[E['top']],
          '#1 opening, flop (Q1)': E[E['top'] & (E['surprise q'] == 'Q1 flop')],
          '#1 opening, hit (Q5)': E[E['top'] & (E['surprise q'] == 'Q5 hit')],
          'pure play LGF/LION, all': E[E['ticker'].isin(['LGF-A', 'LION'])]}
groups.update({f'surprise {q}': g for q, g in E.groupby('surprise q', observed=True)})
for col in COLS:
    t = {(name, per): stats(g[col] if per == 'all' else g.loc[g['period'] == per, col])
         for name, g in groups.items() for per in ('all', 'before 2016', '2016+')}
    p(f'== {col} vs SPY, %'); p(pd.DataFrame(t).T.round(2).to_string(), '\n')

p('== Spearman rank corr, surprise vs window, per period (n events)')
for per, g in [('all', E), ('before 2016', E[E['period'] == 'before 2016']), ('2016+', E[E['period'] == '2016+'])]:
    p(per, {c: round(g['surprise'].rank().corr(g[c].rank()), 3) for c in COLS}, len(g))
p('\n== per ticker: Spearman surprise vs reaction, and #1 hit-minus-flop median reaction %')
for t, g in E.groupby('ticker'):
    hit, flop = g.loc[g['surprise q'] == 'Q5 hit', 'reaction'], g.loc[g['surprise q'] == 'Q1 flop', 'reaction']
    p(f'{t:6s} n={len(g):4d} corr {g["surprise"].rank().corr(g["reaction"].rank()):+.3f}  '
      f'hit-flop {(hit.median() - flop.median()) * 100:+.2f} (n {len(hit)}/{len(flop)})')

p('\n== tails: 15 biggest and smallest reactions (%)')
show = ['friday', 'ticker', 'film', 'gross', 'theaters', 'surprise', 'reaction', 'mon_oc', 'drift20']
T = E.sort_values('reaction')[show].assign(gross=lambda d: (d['gross'] / 1e6).round(1),
                                           **{c: lambda d, c=c: (d[c] * 100).round(2) for c in ['reaction', 'mon_oc', 'drift20']})
p(T.head(15).to_string(index=False)); p(T.tail(15).to_string(index=False), '\n')

# exhibitors: industry weekend gross vs same week a year earlier
W2 = W.sort_values('friday').copy()
prev = W2.set_index(['year', 'week'])['overall']
W2['yoy'] = np.log(W2['overall'].values / prev.reindex(list(zip(W2['year'] - 1, W2['week']))).values)
W2 = W2[~W2['friday'].between('2020-03-01', '2022-06-30') & W2['yoy'].notna() & np.isfinite(W2['yoy'])]
X2 = pd.DataFrame([{'ticker': t, 'friday': f, 'yoy': y, **w} for t in ['IMAX', 'CNK', 'AMC', 'MCS']
                   for f, y in zip(W2['friday'], W2['yoy']) if (w := windows(t, f))])
X2['period'] = np.where(X2['friday'] < '2016-01-01', 'before 2016', '2016+')
X2['yoy q'] = X2.groupby('ticker')['yoy'].transform(lambda s: pd.qcut(s, 5, labels=False)) + 1
for col in ['reaction', 'mon_oc', 'drift20']:
    t = {(f'{tk} Q{int(q)}', per): stats(g[col] if per == 'all' else g.loc[g['period'] == per, col])
         for (tk, q), g in X2.groupby(['ticker', 'yoy q']) if q in (1, 5) for per in ('all', 'before 2016', '2016+')}
    p(f'== exhibitors {col} vs SPY %, weekend gross yoy Q1 (weak) / Q5 (strong)'); p(pd.DataFrame(t).T.round(2).to_string(), '\n')
p('exhibitors Spearman yoy vs reaction:', {t: round(g['yoy'].rank().corr(g['reaction'].rank()), 3) for t, g in X2.groupby('ticker')})

open('engine/reports/boxoffice_stocks.md', 'w').write('# Box office weekend -> studio stock\n\n```\n' + out.getvalue() + '```\n')
print(out.getvalue())
