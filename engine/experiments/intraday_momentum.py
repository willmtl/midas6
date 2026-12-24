"""Market intraday momentum (Gao, Han, Li & Zhou 2018, JFE): the first half-hour return (previous close to 10:00)
and the 15:00-15:30 return predict the last half-hour return (15:30-16:00) of SPY. The paper finds it stronger on
high-volume and high-volatility days. Here on SPY / QQQ 5-minute bars 2017-2026 (data.bars_5m, the cached Polygon
bars), with the volume twist: first half-hour volume relative to its 20-day average, split into terciles.
Trade: at 15:30 go long / short in the sign of r1 (or r1 and r12 when they agree), exit at the close, 1 bp round trip.
Mean bp, t, hit, annualised Sharpe of the daily book [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/intraday_momentum.py"""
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
    if len(b) < 78:   # full sessions only (half days close at 13:00)
        return None
    t = b.index.strftime('%H:%M')
    c = pd.Series(b.close.values, t)
    return dict(d=d, open=b.open.iloc[0], p10=c['09:55'], p15=c['14:55'], p1530=c['15:25'], close=c['15:55'],
                v1=b.volume.values[:6].sum())


def line(lab, x):
    def one(s):
        if len(s) < 20:
            return '   n/a          '
        return f"{s.mean() * 1e4:+5.1f}bp t {s.mean() / s.std() * len(s) ** .5:+4.1f} Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    print(f"  {lab:44s} n {len(x):4d} hit {(x > 0).mean():.0%} | {one(x)} | {one(x[:'2021'])} | {one(x['2022':])}")


for tk in ('SPY', 'QQQ'):
    days = data.bars(tk, '2017-01-01').index
    with ThreadPoolExecutor(8) as ex:
        rows = [r for r in ex.map(lambda d: day_row(tk, d), days) if r]
    df = pd.DataFrame(rows).set_index('d').sort_index()
    prev_ok = df.index.to_series().shift() == pd.Series(days[:-1], days[1:]).reindex(df.index)   # prior row = prior session (not across a dropped half day)
    df['close_prev'] = df.close.shift().where(prev_ok)
    df['r1'] = df.p10 / df.close_prev - 1   # previous 16:00 to 10:00, overnight included as in the paper
    df['r12'] = df.p1530 / df.p15 - 1
    df['r13'] = df.close / df.p1530 - 1
    df['vrel'] = df.v1 / df.v1.rolling(20).mean().shift()
    df['rv'] = (df.close / df.close.shift() - 1).abs().rolling(20).mean().shift()
    df = df.dropna(subset=['r1', 'r12', 'r13', 'vrel', 'rv'])
    print(f"\n{tk} {df.index[0]:%Y-%m-%d}..{df.index[-1]:%Y-%m-%d}  last half-hour mean {df.r13.mean() * 1e4:+.1f}bp sd {df.r13.std() * 1e4:.0f}bp")
    for x in ('r1', 'r12'):
        b = np.polyfit(df[x], df.r13, 1)
        e = df.r13 - np.polyval(b, df[x])
        t = b[0] / np.sqrt((e ** 2).sum() / (len(df) - 2) / ((df[x] - df[x].mean()) ** 2).sum())
        print(f"  slope r13 on {x}: t {t:+.1f}, R2 {np.corrcoef(df[x], df.r13)[0, 1] ** 2 * 100:.2f}%")
    print("  book: sign at 15:30, exit at close, 1bp round trip   [all | <=2021 | 2022+]")
    s1 = np.sign(df.r1) * df.r13 - COST
    line('sign(r1)', s1)
    agree = np.sign(df.r1) == np.sign(df.r12)
    line('sign(r1) when r12 agrees', s1[agree])
    vq = df.vrel.expanding(60).rank(pct=True)   # trailing terciles, as hv below: no full-sample ranks
    for lab, m in (('first 30m volume low tercile', vq < 1 / 3), ('first 30m volume mid', (vq >= 1 / 3) & (vq < 2 / 3)),
                   ('first 30m volume high tercile', vq >= 2 / 3)):
        line(f'sign(r1), {lab}', s1[m])
    hv = df.rv > df.rv.expanding(60).median()   # trailing-only split, no look-ahead
    line('sign(r1), high trailing vol', s1[hv])
    line('sign(r1), high vol + high volume', s1[hv & (vq >= 2 / 3)])
    line('sign(r1), |r1| > 0.5%', s1[df.r1.abs() > .005])
    print("  reversal book (against r1), 1bp round trip; %/yr at 1x notional")
    rv_ = -np.sign(df.r1) * df.r13 - COST
    yrs = len(df) / 252
    for lab, m in (('all days', df.r1.abs() >= 0), ('|r1| > 0.5%', df.r1.abs() > .005), ('|r1| > 1%', df.r1.abs() > .01),
                   ('first 30m volume high tercile', vq >= 2 / 3), ('high vol + high volume', hv & (vq >= 2 / 3))):
        line(f'rev, {lab} ({rv_[m].sum() / yrs * 100:+.1f}%/yr)', rv_[m])
    # Baltussen, Da, Lammers & Martens 2021 / Cheng & Madhavan 2009: dealer gamma and leveraged-ETF rebalancing push the
    # last half-hour in the direction of the day so far (previous close to 15:30), more on big-move days.
    rd = df.p1530 / df.close_prev - 1
    print("  day-so-far books (sign of close-to-15:30 or of r12), 1bp round trip")
    sd = np.sign(rd) * df.r13 - COST
    s12 = np.sign(df.r12) * df.r13 - COST
    for lab, x in (('day all', sd), ('day |rd| > 1%', sd[rd.abs() > .01]), ('day |rd| > 2%', sd[rd.abs() > .02]),
                   ('r12 all', s12), ('r12 |r12| > 0.3%', s12[df.r12.abs() > .003]),
                   ('day & r12 agree, |rd| > 1%', sd[(np.sign(rd) == np.sign(df.r12)) & (rd.abs() > .01)])):
        line(f'{lab} ({x.sum() / yrs * 100:+.1f}%/yr)', x)
