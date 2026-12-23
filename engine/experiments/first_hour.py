"""Does the first hour (09:30-10:30) dictate the rest of the day? QQQ / SPY 5-minute bars 2017-2026.
h1 = 10:25 bar close / 09:30 open - 1; rest = 15:55 close / 10:25 close - 1. Reports: correlation and beta of rest on h1,
same-sign rate, rest by h1 quintile (tails split), share of days whose high / low is set in the first hour, and the
follow trade (sign of h1, 10:30 -> close, 1 bp a side). Halves <2021 | 2021+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/first_hour.py"""
import numpy as np
import pandas as pd
from engine.experiments.orb import bars5

COST = 1e-4


def days(tk):
    rows = []
    for d, g in bars5(tk).groupby(lambda t: t.date()):
        t = g.index.strftime('%H:%M')
        if len(g) < 75 or t[0] != '09:30' or t[-1] != '15:55':
            continue
        h, r = g[t < '10:30'], g[t >= '10:30']
        rows.append(dict(d=pd.Timestamp(d), h1=h.close.iloc[-1] / g.open.iloc[0] - 1,
                         rest=g.close.iloc[-1] / h.close.iloc[-1] - 1,
                         hi1=h.high.max() >= r.high.max(), lo1=h.low.min() <= r.low.min()))
    return pd.DataFrame(rows).set_index('d')


def tstat(x):
    return x.mean() / x.std() * np.sqrt(len(x))


def report(tk, df):
    print(f'\n=== {tk}: {len(df)} sessions ===')
    for name, s in (('all', df), ('<2021', df[df.index < '2021']), ('2021+', df[df.index >= '2021'])):
        b = np.polyfit(s.h1, s.rest, 1)[0]
        same = (np.sign(s.h1) == np.sign(s.rest)).mean()
        f = np.sign(s.h1) * s.rest - 2 * COST
        print(f'{name:6} n {len(s):4}  corr {s.h1.corr(s.rest):+.3f}  beta {b:+.3f}  same sign {same:.1%}  '
              f'high in h1 {s.hi1.mean():.1%}  low in h1 {s.lo1.mean():.1%}  either {(s.hi1 | s.lo1).mean():.1%}  '
              f'follow {f.mean() * 1e4:+.1f}bp t {tstat(f):+.2f}  (gross {(f + 2 * COST).mean() * 1e4:+.1f}bp)')
    f = np.sign(df.h1) * df.rest - 2 * COST
    k = f.abs().sort_values().index[:-int(len(f) * .02)]
    print('follow by year (bp):', (f.groupby(f.index.year).mean() * 1e4).round(1).to_dict())
    print(f'follow without the 2% biggest |P&L| days: {f[k].mean() * 1e4:+.1f}bp t {tstat(f[k]):+.2f}; '
          f'top 10 days sum {f.nlargest(10).sum():+.1%}, bottom 10 {f.nsmallest(10).sum():+.1%}, total {f.sum():+.1%}')
    df = df.assign(q=pd.qcut(df.h1, 5, labels=['Q1 worst', 'Q2', 'Q3', 'Q4', 'Q5 best']), half=np.where(df.index < '2021', '<2021', '2021+'))
    g = df.groupby(['q', 'half'], observed=True).agg(h1=('h1', 'mean'), rest=('rest', 'mean'), med=('rest', 'median'),
                                                    up=('rest', lambda x: (x > 0).mean()), n=('rest', 'size'))
    g[['h1', 'rest', 'med']] *= 100
    print('rest of day by first-hour quintile (%):'); print(g.round(3).to_string())
    for th in (.01, .015, .02):
        for lab, m in (('h1 > +', df.h1 > th), ('h1 < -', df.h1 < -th)):
            s = df[m]
            if len(s) > 5:
                print(f'  {lab}{th:.1%}: n {len(s):3}  rest mean {s.rest.mean():+.2%} median {s.rest.median():+.2%} '
                      f'up {(s.rest > 0).mean():.0%}  t {tstat(s.rest):+.2f}  '
                      f'<2021 {s[s.index < "2021"].rest.mean():+.2%} 2021+ {s[s.index >= "2021"].rest.mean():+.2%}')


if __name__ == '__main__':
    for tk in ('QQQ', 'SPY'):
        report(tk, days(tk))
