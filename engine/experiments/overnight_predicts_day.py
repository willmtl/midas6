"""Does the Nasdaq overnight move (futures trading while cash is closed) predict the next regular session?
Overnight = QQQ open_t / close_{t-1} - 1: the 09:30 open prices in what NQ futures did overnight (NQ=F daily bars
run 18:00-17:00 ET, so they can't split night from day; QQQ open/close can).
Day = close_t / open_t - 1: what you could still trade after seeing the night.
Tables: corr, sign agreement, day return by overnight bucket (tails split, not averaged), eras, and a follow/fade
book (long or short QQQ open->close in the overnight's direction), each half and without the 10 best days.
Run: deck-stack exec backend -- python -u engine/experiments/overnight_predicts_day.py [TICKER]"""
import sys
import numpy as np, pandas as pd
import yfinance as yf

TICKER = sys.argv[1] if len(sys.argv) > 1 else 'QQQ'
BINS = [-1, -0.02, -0.01, -0.005, -0.0025, 0, 0.0025, 0.005, 0.01, 0.02, 1]
ERAS = [('1999', '2008'), ('2009', '2019'), ('2020', '2026')]

raw = yf.download(TICKER, start='1999-03-10', auto_adjust=True, progress=False, multi_level_index=False)
d = pd.DataFrame({'on': raw.Open / raw.Close.shift() - 1, 'day': raw.Close / raw.Open - 1}).dropna()
d = d[d.on != 0]


def tstat(x):
    return x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 1 else np.nan


def summary(x, label):
    c = x.on.corr(x.day)
    agree = (np.sign(x.on) == np.sign(x.day)).mean()
    book = np.sign(x.on) * x.day
    sh = book.mean() / book.std() * np.sqrt(252)
    trim = book.drop(book.nlargest(10).index)
    print(f'{label:>11} n {len(x):5d}  corr {c:+.3f}  same sign {agree:.1%}  follow book {book.mean()*1e4:+.1f}bp/day '
          f't {tstat(book):+.1f} Sharpe {sh:+.2f} | ex-10-best {trim.mean()*1e4:+.1f}bp t {tstat(trim):+.1f}')


print(f'{TICKER} {d.index[0].date()}..{d.index[-1].date()}  day mean {d.day.mean()*1e4:+.2f}bp\n')
summary(d, 'all')
for a, b in ERAS:
    summary(d.loc[a:b], f'{a}-{b[2:]}')
half = d.index[len(d) // 2]
summary(d.loc[:half], 'first half')
summary(d.loc[half:], 'second half')

print('\nDay return (open->close) by overnight bucket, per era: mean bp, t, % up, n')
d['b'] = pd.cut(d.on, BINS)
for a, b in [('1999', '2026')] + ERAS:
    print(f'-- {a}-{b}')
    for k, g in d.loc[a:b].groupby('b', observed=True).day:
        print(f'  {str(k):>18} {g.mean()*1e4:+7.1f}bp t {tstat(g):+5.1f}  up {(g > 0).mean():5.1%}  n {len(g):5d}')
