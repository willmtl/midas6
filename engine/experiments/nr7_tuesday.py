"""Two classic short-term patterns on SPY / QQQ 2017-2026:
- NR7 (Crabel 1990, "Day Trading with Short Term Price Patterns and Opening Range Breakout"): after the narrowest
  high-low range of the last 7 days, the next day's move is larger and follows the opening range breakout. Next-day
  |open->close| on NR7 days vs others, and a 30-minute ORB (5-minute bars: direction of the 9:30-10:00 move, held from
  10:00 to the 15:55 bar close), 1 bp round trip, on days after NR7 vs all days.
- Turnaround Tuesday (Connors & Alvarez, "Short Term Trading Strategies That Work"; Cross 1973 weekend effect): buy
  Monday's close after a down Monday (close < Friday close), sell Tuesday's close; plus day-of-week mean returns.
Mean bp, t, Sharpe of the trading days [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/nr7_tuesday.py"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data

COST = 1e-4


def day_row(tk, d):
    try:
        b = data.bars_5m(tk, d.strftime('%Y-%m-%d'))
    except Exception:
        return None
    if len(b) < 78:
        return None
    return dict(d=d, o=b.open.iloc[0], p10=b.close.iloc[5], p1555=b.close.iloc[-2])


def line(lab, x):
    def one(s):
        return f"{s.mean() * 1e4:+5.1f}bp t {s.mean() / s.std() * len(s) ** .5:+4.1f} Shp {s.mean() / s.std() * 252 ** .5:+.2f}" if len(s) > 20 else 'n/a'
    print(f"  {lab:34s} n {len(x):4d} hit {(x > 0).mean():.0%} | " + ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':])))


for tk in ('SPY', 'QQQ'):
    b = data.bars(tk, '2016-06-01')
    rng = b.high - b.low
    nr7 = (rng <= rng.rolling(7).min()).shift().fillna(False).astype(bool)   # yesterday was NR7
    oc = (b.close / b.open - 1).abs()
    with ThreadPoolExecutor(8) as ex:
        m = pd.DataFrame([r for r in ex.map(lambda d: day_row(tk, d), b['2017':].index) if r]).set_index('d')
    orb = (np.sign(m.p10 / m.o - 1) * (m.p1555 / m.p10 - 1) - COST)
    print(f"\n{tk}  NR7-next days {nr7['2017':].mean():.0%}; next-day |open->close| after NR7 {oc[nr7]['2017':].mean() * 100:.2f}% vs other {oc[~nr7]['2017':].mean() * 100:.2f}%")
    line('ORB 30m, all days', orb)
    line('ORB 30m, day after NR7', orb[nr7.reindex(orb.index).fillna(False)])
    r = b.adj_close.pct_change()['2017':]
    dow = r.index.dayofweek
    print('  day-of-week mean bp: ' + ' '.join(f"{n} {r[dow == i].mean() * 1e4:+.1f}" for i, n in enumerate('Mon Tue Wed Thu Fri'.split())))
    tue = r.shift(-1)[(dow == 0) & (r < 0)].dropna() - COST
    line('Tuesday after a down Monday', tue)
    line('Tuesday after an up Monday', r.shift(-1)[(dow == 0) & (r >= 0)].dropna())
    line('any day after a down day', r.shift(-1)[r < 0].dropna())
