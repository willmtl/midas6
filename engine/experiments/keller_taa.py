"""Tactical asset allocation rules from outside sources, monthly on ETFs 2017-2026:
- Faber 2007 ("A quantitative approach to tactical asset allocation", GTAA 5): SPY EFA IEF VNQ DBC, 20% each when
  the month-end close is above its 10-month SMA, else that slice in SHY.
- Keller & Keuning 2017 VAA-G4 ("Breadth momentum and vigilant asset allocation"): momentum 13612W = 12 r1 + 4 r3 +
  2 r6 + r12; offensive SPY EFA EEM AGG, defensive LQD IEF SHY; if every offensive score > 0, all in the best
  offensive, else all in the best defensive. Also a QQQ variant (offensive QQQ SPY EFA EEM).
- Keller & Keuning 2018 DAA-G12 ("Breadth momentum and the canary universe"): canary VWO BND; risky SPY IWM QQQ VGK
  EWJ EEM VNQ DBC GLD TLT HYG LQD (top 6), cash SHY IEF SHV (best 1); bad canaries 0 / 1 / 2 = 100 / 50 / 0% risky.
Monthly rebalance at the close, 5 bp per side of turnover. CAGR / Sharpe / max DD [all | <=2021 | 2022+],
vs QQQ and 60/40 SPY/IEF.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/keller_taa.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.income_etfs import total_return

COST = 5e-4
TK = 'SPY EFA IEF VNQ DBC SHY EEM AGG LQD QQQ IWM VGK EWJ GLD TLT HYG VWO BND SHV'.split()
m = pd.DataFrame({t: total_return(t, '2015-01-01')[0] for t in TK})   # total return: adj_close is split-only (bond sleeves are mostly coupons)
m = m.resample('ME').last()[lambda x: x.index <= m.index[-1]]   # data ends mid-December: drop the partial month
r = m.pct_change()
mo = 12 * r + 4 * m.pct_change(3) + 2 * m.pct_change(6) + m.pct_change(12)


def run(w):
    w = w.fillna(0)
    return ((w.shift() * r).sum(1) - w.diff().abs().sum(1).shift() * COST)['2017':]


def best(row, names, k=1):
    return row[names].nlargest(k).index


W = {}
w = pd.DataFrame(0.0, m.index, TK)
for t in ['SPY', 'EFA', 'IEF', 'VNQ', 'DBC']:
    on = m[t] > m[t].rolling(10).mean()
    w[t] += .2 * on
    w['SHY'] += .2 * ~on
W['Faber GTAA5'] = w
for lab, off in (('VAA-G4', ['SPY', 'EFA', 'EEM', 'AGG']), ('VAA-G4 QQQ', ['QQQ', 'SPY', 'EFA', 'EEM'])):
    w = pd.DataFrame(0.0, m.index, TK)
    for d, row in mo.dropna(subset=off + ['LQD', 'IEF', 'SHY']).iterrows():
        w.loc[d, best(row, off if (row[off] > 0).all() else ['LQD', 'IEF', 'SHY'])] = 1
    W[lab] = w
risky = 'SPY IWM QQQ VGK EWJ EEM VNQ DBC GLD TLT HYG LQD'.split()
w = pd.DataFrame(0.0, m.index, TK)
for d, row in mo.dropna(subset=risky + ['VWO', 'BND', 'SHY', 'IEF', 'SHV']).iterrows():
    f = 1 - (row[['VWO', 'BND']] <= 0).sum() / 2
    w.loc[d, best(row, risky, 6)] += f / 6
    w.loc[d, best(row, ['SHY', 'IEF', 'SHV'])] += 1 - f
W['DAA-G12'] = w
for t in ('QQQ',):
    w = pd.DataFrame(0.0, m.index, TK); w[t] = 1; W['QQQ buy-and-hold'] = w
w = pd.DataFrame(0.0, m.index, TK); w['SPY'], w['IEF'] = .6, .4; W['60/40 SPY/IEF'] = w


def show(x):
    def one(s):
        e = (1 + s).cumprod()
        return f"CAGR {(e.iloc[-1] ** (12 / len(s)) - 1) * 100:+5.1f}% Shp {s.mean() / s.std() * 12 ** .5:.2f} DD {(e / e.cummax().clip(lower=1) - 1).min() * 100:+5.1f}%"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


print("[all | <=2021 | 2022+]")
for lab, w in W.items():
    print(f"  {lab:18s} {show(run(w))}")
