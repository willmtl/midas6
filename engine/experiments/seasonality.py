#!/usr/bin/env python3
"""SEASONALITY: do calendar months / windows predict index and sector returns?

Total-return (auto-adjusted) daily closes from yfinance, SPY 1993+, sector SPDRs 1999+.
1. Month of year: SPY mean monthly return per calendar month, t-stat, and halves (pre/post 2010) for stability.
2. Halloween: Nov-Apr vs May-Oct; turn of month: last day + first 3 days vs the rest.
3. Sectors: excess vs SPY per calendar month. Tradeable test, no lookahead: each month hold the top-k sectors by
   their mean same-month excess over all prior years (min 5 years), 10 bps per switch; score 2010+.

Run in the backend container:
  deck-stack exec backend -- python -u engine/experiments/seasonality.py
"""
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf

SECT = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
COST = 0.001


def t(x):
    x = x.dropna()
    return x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 else np.nan


px = yf.download(["SPY", "QQQ"] + SECT, start="1993-01-01", auto_adjust=True, progress=False)["Close"]
rd = px.pct_change()
rm = px[px.index < px.index[-1].to_period("M").to_timestamp()].resample("ME").last().pct_change()   # drop the (possibly partial) last month

print("1. MONTH OF YEAR, SPY monthly return %  [all 1993+ | 1993-2009 | 2010+]  (t all)")
s = rm.SPY.dropna()
for m in range(1, 13):
    x = s[s.index.month == m]
    a, b = x[x.index.year < 2010], x[x.index.year >= 2010]
    print(f"  {m:2d}  {x.mean()*100:5.2f} | {a.mean()*100:5.2f} | {b.mean()*100:5.2f}   t {t(x):4.1f}  win {(x>0).mean():.0%}")
# stability: correlation of month means between halves
ma = s[s.index.year < 2010].groupby(s[s.index.year < 2010].index.month).mean()
mb = s[s.index.year >= 2010].groupby(s[s.index.year >= 2010].index.month).mean()
print(f"  month-mean correlation 1993-2009 vs 2010+: {ma.corr(mb):.2f}")

print("\n2. WINDOWS, SPY and QQQ daily mean bps, annualised (x252)")
for tk in ("SPY", "QQQ"):
    r = rd[tk].dropna()
    win = r.index.month.isin([11, 12, 1, 2, 3, 4])
    print(f"  {tk} Nov-Apr {r[win].mean()*252*100:5.1f}%/yr (t {t(r[win]):.1f})  May-Oct {r[~win].mean()*252*100:5.1f}%/yr "
          f"(t {t(r[~win]):.1f})  diff t {(r[win].mean()-r[~win].mean())/np.sqrt(r[win].var()/win.sum()+r[~win].var()/(~win).sum()):.1f}")
    for lab, sub in (("pre-2010", r.index.year < 2010), ("2010+", r.index.year >= 2010)):
        rr, w = r[sub], win[sub]
        print(f"      {lab:8s} Nov-Apr {rr[w].mean()*252*100:5.1f}%  May-Oct {rr[~w].mean()*252*100:5.1f}%")
    ym = r.index.to_period("M")
    pos = pd.Series(r.groupby(ym).cumcount().values, r.index)
    rev = pd.Series(r[::-1].groupby(ym[::-1]).cumcount().values[::-1], r.index)
    tom = (pos < 3) | (rev == 0)
    print(f"      turn of month (last + first 3 days) {r[tom].mean()*1e4:4.1f} bps/day vs rest {r[~tom].mean()*1e4:4.1f} "
          f"({tom.mean():.0%} of days carry {r[tom].sum()/r.sum():.0%} of the sum); 2010+ {r[tom & (r.index.year>=2010)].mean()*1e4:4.1f} vs "
          f"{r[~tom & (r.index.year>=2010)].mean()*1e4:4.1f}")

print("\n3. SECTORS: excess vs SPY by calendar month, % (1999+), t>2 starred")
ex = rm[SECT].sub(rm.SPY, axis=0).dropna()
tab = ex.groupby(ex.index.month).mean() * 100
tt = ex.groupby(ex.index.month).agg(t)
print("      " + " ".join(f"{c:>6s}" for c in SECT))
for m in tab.index:
    print(f"  {m:2d}  " + " ".join(f"{tab.loc[m,c]:5.2f}{'*' if abs(tt.loc[m,c])>2 else ' '}" for c in SECT))
print(f"  cells |t|>2: {(tt.abs()>2).sum().sum()} of {tt.size} (chance ~{tt.size*0.046:.0f})")
ha, hb = ex[ex.index.year < 2013], ex[ex.index.year >= 2013]
ca = ha.groupby(ha.index.month).mean().stack()
cb = hb.groupby(hb.index.month).mean().stack()
print(f"  sector x month cell correlation 1999-2012 vs 2013+: {ca.corr(cb):.2f}")

print("\n   Tradeable: hold top-k by prior-years same-month excess, scored 2010+ (excess vs SPY, %/yr, IR, hit)")
for k in (1, 3):
    out = []
    prev = set()
    for d in ex.index[ex.index.year >= 2010]:
        hist = ex[(ex.index < d) & (ex.index.month == d.month)]
        if len(hist) < 5:
            continue
        pick = set(hist.mean().nlargest(k).index)
        cost = COST * len(pick ^ prev) / k / 2
        prev = pick
        out.append(ex.loc[d, list(pick)].mean() - cost)
    o = pd.Series(out)
    print(f"   top {k}: {o.mean()*12*100:5.2f}%/yr  IR {o.mean()/o.std()*np.sqrt(12):.2f}  t {t(o):.1f}  hit {(o>0).mean():.0%}  n {len(o)}")
    # worst-k control: should be the mirror if seasonality is real
    o2 = pd.Series([ex.loc[d, list(ex[(ex.index < d) & (ex.index.month == d.month)].mean().nsmallest(k).index)].mean()
                    for d in ex.index[ex.index.year >= 2010]])
    print(f"   bottom {k} (control): {o2.mean()*12*100:5.2f}%/yr  t {t(o2):.1f}")
