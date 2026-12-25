"""Exits for the pe_z_rsi.py rule under a hard limit of 30 CALENDAR days: fixed holds and early exits. Entry next close after the
signal, exit at the close (early exits: the close after the condition is seen), 15 bp a side. Trade returns and minus SPY; Covid included.
  python -I engine/experiments/pe_z_rsi_exits.py engine/.cache/pe_z engine/.cache/sse/SPY.json"""
import contextlib, io, json, sys
import numpy as np
import pandas as pd

with contextlib.redirect_stdout(io.StringIO()): exec(open('engine/experiments/pe_z_rsi_book.py', encoding='utf-8').read())
RS = rsi.values; sp = spy.values; MA = X.rolling(20).mean().values
cap = np.array([ix.searchsorted(d + pd.Timedelta(days=30), side='right') - 1 for d in ix])   # last session within 30 calendar days of the buy
SG = [(i + 1, c) for i, c in sig if ix[i + 1] + pd.Timedelta(days=30) <= ix[-1]]
print(len(SG), 'closed trades; sessions inside 30 calendar days: median', int(np.median([cap[a] - a for a, _ in SG])), 'min/max', min(cap[a] - a for a, _ in SG), max(cap[a] - a for a, _ in SG))


def run(rule):
    o = []
    for a, c in SG:
        e = cap[a]
        if isinstance(rule, int): b = min(a + rule, e)
        else:
            k = next((j for j in range(a + 1, e) if rule(a, j, c)), None); b = e if k is None else k + 1
        o.append((ix[a], V[b, c] / V[a, c] - 1.003, V[b, c] / V[a, c] - 1.003 - (sp[b] / sp[a] - 1), b - a))
    return pd.DataFrame(o, columns=['d', 'r', 'x', 'h'])


def show(lab, t):
    m = t.d.dt.to_period('M').astype(str); ts = lambda v: v.mean() * len(v) / ((v - v.mean()).groupby(m).sum() ** 2).sum() ** .5; a = t.d < '2020'; s = t.x.sort_values(); k = max(1, len(s) // 20)
    print(f'{lab:34s} mean {t.r.mean() * 100:+.1f}% med {t.r.median() * 100:+.1f}% win {(t.r > 0).mean() * 100:.0f}% worst {t.r.min() * 100:.0f}% | vs SPY {t.x.mean() * 100:+.1f}% t{ts(t.x):+.1f} [{t.x[a].mean() * 100:+.1f}|{t.x[~a].mean() * 100:+.1f}] ex-top5% {s.iloc[:-k].mean() * 100:+.1f}% | held {t.h.mean():.0f} sessions, per session {t.x.sum() / t.h.sum() * 1e4:+.0f} bp')


for h in (1, 3, 5, 10, 15, 18): show(f'sell after {h} sessions', run(h))
show('sell at 30 calendar days', run(99))
R_ = {f'target +{int(g * 100)}%, else day 30': (lambda a, j, c, g=g: V[j, c] / V[a, c] - 1 >= g) for g in (.05, .08, .10, .15)}
R_ |= {f'RSI over {k}, else day 30': (lambda a, j, c, k=k: RS[j, c] > k) for k in (50, 60, 70)}
R_ |= {f'stop -{int(g * 100)}%, else day 30': (lambda a, j, c, g=g: V[j, c] / V[a, c] - 1 <= -g) for g in (.05, .08, .12)}
R_ |= {'target +10% or stop -8%': lambda a, j, c: not -.08 < V[j, c] / V[a, c] - 1 < .10, 'RSI back under 30, else day 30': lambda a, j, c: RS[j, c] < 30, 'closes under 20d avg after being over': lambda a, j, c: V[j, c] < MA[j, c] and V[j - 1, c] >= MA[j - 1, c]}
for k, f in R_.items(): show(k, run(f))
print('\naverage path vs SPY after the buy, %:', {k: round(float(np.nanmean([V[min(a + k, n - 1), c] / V[a, c] - sp[min(a + k, n - 1)] / sp[a] for a, c in SG])) * 100, 1) for k in (1, 2, 3, 5, 7, 10, 12, 15, 18, 20, 25, 30, 40)})
t = run(99); print('exit-day trades by year vs SPY:', {int(y): f'{v.mean() * 100:+.1f}% n{len(v)}' for y, v in t.groupby(t.d.dt.year).x})
