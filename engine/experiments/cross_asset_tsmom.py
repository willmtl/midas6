"""Two lead-lag predictors, 2017+ daily bars.
1. Cross-asset time-series momentum (Pitkajarvi, Suominen & Vaittinen 2020, JFE): past 12-month bond returns predict
   stock returns positively (bonds rally into risk-off, then risk premia pay). Signal = IEF / TLT 12-month return at
   month end; slope t of next 1m / 3m SPY and QQQ returns; book long QQQ next month when the bond 12m return > 0, and
   the paper's combo: long when sign(own 12m) + sign(bond 12m) > 0.
2. Large-to-small lead-lag (Lo & MacKinlay 1990, RFS): large-cap returns lead small caps. Slope t of IWM's next-day
   (close->close and next open->close) return on today's SPY/QQQ return, and on today's SPY-IWM gap.
Results [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/cross_asset_tsmom.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.income_etfs import total_return


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


def show(z, k):
    return ' | '.join(f"CAGR {((1 + s).prod() ** (k / len(s)) - 1) * 100:+5.1f}% Shp {s.mean() / s.std() * k ** .5:.2f}"
                      for s in (z, z[:'2021'], z['2022':]))


B = {tk: data.bars(tk, '2016-12-01') for tk in ('IEF', 'TLT', 'SPY', 'QQQ', 'IWM')}
d = pd.DataFrame({tk: total_return(tk, '2016-12-01')[0] for tk in B}).dropna()   # total return: the paper's bond signal is a total return (IEF/TLT pay ~2-4%/yr), and so is holding SPY/QQQ
m = d.resample('ME').last()
if d.index[-1] < d.index[-1] + pd.offsets.BMonthEnd(0):   # partial last month (data ends mid-month): drop it
    m = m.iloc[:-1]
print("cross-asset TSMOM, monthly  [all | <=2021 | 2022+]")
for bd in ('IEF', 'TLT'):
    s12 = m[bd].pct_change(12)
    for tk in ('SPY', 'QQQ'):
        for h in (1, 3):
            x = pd.DataFrame({'x': s12, 'y': m[tk].shift(-h) / m[tk] - 1}).dropna()
            print(f"  {bd} 12m -> {tk} next {h}m slope t " + ' | '.join(f"{tstat(s.x, s.y) / h ** .5:+.1f}" for s in (x, x[:'2021'], x['2022':]))   # overlapping h-month windows: t / sqrt(h) (rough)
                  + f" (n {len(x)})")
for tk in ('SPY', 'QQQ'):
    y = m[tk].pct_change().shift(-1)
    own, bond = np.sign(m[tk].pct_change(12)), np.sign(m.IEF.pct_change(12))
    ok = own.notna() & bond.notna() & y.notna()
    print(f"  {tk} buy-and-hold          {show(y[ok], 12)}")
    print(f"  {tk} long if IEF 12m > 0   {show(y.where(bond > 0, 0)[ok], 12)}")
    print(f"  {tk} long if own 12m > 0   {show(y.where(own > 0, 0)[ok], 12)}")
    print(f"  {tk} long if own+bond > 0  {show(y.where(own + bond > 0, 0)[ok], 12)}")

r = d.pct_change()
iwm_oc = (B['IWM'].close / B['IWM'].open - 1).reindex(d.index)   # same-day open->close is split-safe
print("\nlead-lag: IWM next day on today's large-cap return, slope t  [all | <=2021 | 2022+]")
for lab, x in (('SPY', r.SPY), ('QQQ', r.QQQ), ('SPY-IWM', r.SPY - r.IWM)):
    for yl, y in (('close->close', r.IWM.shift(-1)), ('open->close', iwm_oc.shift(-1))):
        z = pd.DataFrame({'x': x, 'y': y}).dropna()
        print(f"  {lab:8s} -> IWM {yl:13s} " + ' | '.join(f"{tstat(s.x, s.y):+.1f}" for s in (z, z[:'2021'], z['2022':])))
z2 = np.sign(r.SPY).shift() * iwm_oc - 2e-4
print(f"  book IWM open->close, sign of yesterday's SPY: {show(z2.dropna(), 252)}")
