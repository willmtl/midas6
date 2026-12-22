"""Intraday volume tests on QQQ and SPY, 5-minute bars 2017-2026 (Polygon, with volume):
1. VWAP side at 10:30 / 12:00 / 15:00: long above session VWAP, short below, hold to the close (trend-day idea).
2. VWAP stretch: at 12:00 / 14:00, |price - VWAP| > k x the session's std of (close - VWAP) so far: fade it to the close.
3. Relative volume ORB (Zarattini & Aziz "stocks in play" filter on an index): first 30 min return sign, taken at 10:00
   to the close, only when first-30-min volume / its 20-day average > 1.5 (and < 0.8 for contrast).
4. Close vs VWAP (buying pressure into the close): next day close-to-close and overnight return, by side.
1 bp a side on each intraday trade. Mean bps per trade, t, n; IS <= 2021 | OOS 2022+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/vwap_batch.py"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data, indicators as ind

COST = 2e-4   # round trip


def day_rows(tk, d):
    try:
        b = data.bars_5m(tk, d.strftime('%Y-%m-%d'))
    except Exception:
        return None
    if len(b) < 70 or b.volume.sum() == 0:
        return None
    b = b.copy(); b['vwap'] = ind.vwap(b).values
    hm = b.index.strftime('%H:%M'); px = dict(zip(hm, b.close)); vw = dict(zip(hm, b.vwap))
    close = b.close.iloc[-1]; dev = (b.close - b.vwap).values
    r = dict(d=d, open=b.open.iloc[0], close=close, vwap_close=b.vwap.iloc[-1], v30=b.volume.iloc[:6].sum(),
             px1000=b.open.iloc[6])
    for t in ('10:25', '11:55', '13:55', '14:55'):
        if t in px:
            i = list(hm).index(t)
            r[f'p{t}'], r[f'v{t}'], r[f's{t}'] = px[t], vw[t], dev[:i + 1].std()
    return r


def show(x):
    x = pd.Series(x).dropna()
    if len(x) < 10:
        return f"n {len(x):4d}"
    return f"{x.mean() * 1e4:+6.1f}bp t {x.mean() / x.std() * np.sqrt(len(x)):+5.1f} n {len(x):4d}"


def line(k, x):
    x = pd.Series(x).dropna()
    print(f"  {k:44s} {show(x)} | {show(x[:'2021'])} | {show(x['2022':])}")


for tk in ('QQQ', 'SPY'):
    days = data.bars(tk, '2017-01-01').index
    with ThreadPoolExecutor(8) as ex:
        rows = [r for r in ex.map(lambda d: day_rows(tk, d), days) if r]
    D = pd.DataFrame(rows).set_index('d').sort_index()
    print(f"{tk}: {len(D)} days. [all | <=2021 | 2022+], net of {COST * 1e4:.0f} bp round trip")
    for t, lab in (('10:25', '10:30'), ('11:55', '12:00'), ('14:55', '15:00')):
        side = np.sign(D[f'p{t}'] - D[f'v{t}'])
        rr = D.close / D[f'p{t}'] - 1
        line(f'1. VWAP side at {lab}, hold to close', side * rr - COST)
        line(f'   (long-only above VWAP at {lab})', (rr - COST).where(side > 0))
    for t, lab in (('11:55', '12:00'), ('13:55', '14:00')):
        z = (D[f'p{t}'] - D[f'v{t}']) / D[f's{t}']
        rr = D.close / D[f'p{t}'] - 1
        for k in (1.5, 2.0):
            line(f'2. fade |z|>{k} at {lab}', (-np.sign(z) * rr - COST).where(z.abs() > k))
    rv = D.v30 / D.v30.rolling(20).mean().shift()
    s30 = np.sign(D.px1000 - D.open); rr = D.close / D.px1000 - 1
    line('3. ORB-30 direction 10:00->close, all days', s30 * rr - COST)
    line('   rel vol > 1.5', (s30 * rr - COST).where(rv > 1.5))
    line('   rel vol > 2.0', (s30 * rr - COST).where(rv > 2.0))
    line('   rel vol < 0.8', (s30 * rr - COST).where(rv < .8))
    above = D.close > D.vwap_close
    dv = data.dividends(tk)   # raw 5-min prices: add the next day's ex-dividend cash back (holder keeps it)
    dvn = (pd.Series(dv.cash_amount.values, pd.to_datetime(dv.ex_dividend_date)).groupby(level=0).sum()
           if len(dv) else pd.Series(dtype=float)).reindex(D.index).fillna(0).shift(-1)
    nxt = (D.close.shift(-1) + dvn) / D.close - 1; ovn = (D.open.shift(-1) + dvn) / D.close - 1
    line('4. next day c/c, close above VWAP', nxt.where(above))
    line('   next day c/c, close below VWAP', nxt.where(~above))
    line('   overnight, close above VWAP', ovn.where(above))
    line('   overnight, close below VWAP', ovn.where(~above))
    line('   all days next c/c (reference)', nxt)
    # 5. Is "below VWAP -> overnight up" just the down-day / low-IBS reversal? Controls, 2x2 cells, and an overnight book.
    hl = data.bars(tk, '2017-01-01')[['high', 'low']].reindex(D.index)
    dn, lowibs = D.close < D.open, (D.close - hl.low) / (hl.high - hl.low) < .5
    for k, m in (('down day (c<o)', dn), ('IBS < 0.5', lowibs), ('below VWAP & up day', ~above & ~dn),
                 ('above VWAP & down day', above & dn), ('below VWAP & IBS >= 0.5', ~above & ~lowibs),
                 ('IBS < 0.5 & above VWAP', above & lowibs)):
        line(f'5. overnight, {k}', ovn.where(m))
    dev = D.close / D.vwap_close - 1
    for q, x in ovn.groupby(pd.qcut(dev, 5, labels=False)):
        line(f'   overnight, close/VWAP quintile {q} (0 = furthest below)', x)
    for k, m in (('always', pd.Series(True, D.index)), ('below VWAP', ~above), ('IBS < 0.5', lowibs), ('down day', dn)):
        x = (ovn - COST).where(m, 0).fillna(0)
        e = (1 + x).cumprod()
        print(f"   book overnight {k:11s}: CAGR {(e.iloc[-1] ** (252 / len(x)) - 1) * 100:5.1f}% Sharpe "
              f"{x.mean() / x.std() * 252 ** .5:.2f} DD {(e / e.cummax().clip(lower=1) - 1).min() * 100:5.1f}% in {m.mean():.0%} of nights")
