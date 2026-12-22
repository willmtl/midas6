"""What does SPY do 1-5 days after a gap up, by gap size and by how the gap day closes?
Gap = open_t / close_{t-1} - 1 > 0. Close type on the gap day:
  extend  = close > open (gap held and extended)
  fade    = prev close < close <= open (gap partly given back)
  filled  = close <= prev close (gap fully filled, red day)
Forward returns from the gap-day close to close t+1/t+3/t+5, minus the all-days mean for the same horizon
(excess), t-stats with effective n capped at the non-overlapping h-day windows spanned (gap days cluster).
Era splits 1993-08 / 09-19 / 20+. ATH tables: distance below ATH at the prior close, excess vs all days in the same ATH bucket.
Run: deck-stack exec backend -- python -u engine/experiments/spy_gap_up.py"""
import sys
import numpy as np, pandas as pd
import yfinance as yf  # DB candles start 2015; yfinance total-return bars go back to 1993

TICKER = sys.argv[1] if len(sys.argv) > 1 else 'SPY'
H = [1, 3, 5]
BINS = [0, 0.0025, 0.005, 0.01, 0.02, 1]
LABELS = ['0-0.25%', '0.25-0.5%', '0.5-1%', '1-2%', '>2%']
ERAS = [('1993', '2008'), ('2009', '2019'), ('2020', '2026')]

raw = yf.download(TICKER, start='1993-01-01', auto_adjust=True, progress=False, multi_level_index=False)
d = raw[['Open', 'Close']].set_axis(['o', 'c'], axis=1).dropna()
d['pc'] = d.c.shift()
d['gap'] = d.o / d.pc - 1
d['day'] = d.c / d.pc - 1
for h in H:
    d[f'f{h}'] = d.c.shift(-h) / d.c - 1
d = d.dropna(subset=['gap'])
base = {h: d[f'f{h}'].mean() for h in H}
d['ctype'] = np.select([d.c > d.o, d.c > d.pc], ['extend', 'fade'], 'filled')
d['size'] = pd.cut(d.gap, BINS, labels=LABELS)
# distance below all-time high at the prior close (known before the open)
d['ath'] = pd.cut(1 - d.pc / d.pc.cummax(), [-1, 0.01, 0.03, 0.07, 0.15, 1], labels=['<1%', '1-3%', '3-7%', '7-15%', '>15%'])
for h in H:
    d[f'b{h}'] = base[h]
    d[f'a{h}'] = d.groupby('ath', observed=True)[f'f{h}'].transform('mean')  # same-ATH-bucket all-days baseline
g = d[d.gap > 0]
print(f'{TICKER} {d.index[0].date()}..{d.index[-1].date()}  days {len(d)}  gap-up days {len(g)}')
print('all-days mean fwd %: ' + '  '.join(f'{h}d {base[h]*100:.3f}' for h in H))


def t(x, h=1):   # h-day forward windows overlap (gap-up days are ~half of all days): effective n capped at the non-overlapping h-day windows spanned
    if len(x) <= 2 or not x.std() > 0:
        return np.nan
    span = d.index.get_loc(x.index[-1]) - d.index.get_loc(x.index[0]) + h
    return x.mean() / x.std() * np.sqrt(min(len(x), max(span / h, 1)))


def table(x, by, b='b'):
    rows = []
    for k, s in x.groupby(by, observed=True):
        r = dict(zip(by, k if isinstance(k, tuple) else (k,)), n=len(s))
        for h in H:
            e = (s[f'f{h}'] - s[f'{b}{h}']).dropna()
            r[f'{h}d_ex%'] = round(e.mean() * 100, 3)
            r[f'{h}d_t'] = round(t(e, h), 2)
            r[f'{h}d_hit'] = round((s[f'f{h}'].dropna() > 0).mean(), 2)
        rows.append(r)
    return pd.DataFrame(rows).to_string(index=False)


pd.set_option('display.width', 200)
print('\n=== by gap size ===');                print(table(g, ['size']))
print('\n=== by close type ===');              print(table(g, ['ctype']))
print('\n=== gap size x close type ===');      print(table(g, ['size', 'ctype']))
for a, b in ERAS:
    print(f'\n=== era {a}-{b}: size x close type ===')
    print(table(g.loc[a:b], ['size', 'ctype']))
print('\n=== all days by ATH distance (excess vs all days) ===');  print(table(d, ['ath']))
print('\n=== gap-up days by ATH distance (excess vs same-ATH all days) ===');  print(table(g, ['ath'], 'a'))
print('\n=== ATH x close type (vs same-ATH all days) ===');  print(table(g, ['ath', 'ctype'], 'a'))
print('\n=== ATH x gap size (vs same-ATH all days) ===');  print(table(g, ['ath', 'size'], 'a'))
for a, b in ERAS:
    print(f'\n=== era {a}-{b}: ATH x close type (vs same-ATH all days) ===')
    print(table(g.loc[a:b], ['ath', 'ctype'], 'a'))
print('\n=== reference: gap-down days by close type ===')
print(table(d[d.gap < 0], ['ctype']))
