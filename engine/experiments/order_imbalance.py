"""Order imbalance and market returns (Chordia, Roll & Subrahmanyam 2002, JFE; Chordia & Subrahmanyam 2004): daily
order imbalance moves the index the same day and, after controlling for that, predicts the next day (positive: dealers
work the imbalance off over several days). No trade signs here, so a bar tick rule on 5-minute bars: OIB = sum of
sign(close - open) x volume / total volume, for the whole day and the last hour. SPY / QQQ 2017-2026 (data.bars_5m).
Slope t of next overnight (close -> open), next day (close -> close) and next intraday on OIB, alone and with the day's
return as control, [all | <=2021 | 2022+]. Book: QQQ held overnight only when the day's OIB is in its trailing top
half, vs overnight every day, 1 bp per round trip.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/order_imbalance.py"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data

COST = 1e-4


def day(tk, d):
    try:
        b = data.bars_5m(tk, d.strftime('%Y-%m-%d'))
    except Exception:
        return None
    if len(b) != 78:
        return None
    s = np.sign(b.close.values - b.open.values) * b.volume.values
    return dict(d=d, oib=s.sum() / b.volume.sum(), oib_h=s[-12:].sum() / b.volume.values[-12:].sum(),
                o=b.open.iloc[0], c=b.close.iloc[-1])


def ts(X, y):
    X = np.column_stack([np.ones(len(y)), X])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    return b[1] / np.sqrt(np.linalg.inv(X.T @ X)[1, 1] * (e @ e) / (len(y) - X.shape[1]))


for tk in ('SPY', 'QQQ'):
    with ThreadPoolExecutor(8) as ex:
        idx = data.bars(tk, "2017-01-01").index
        df = pd.DataFrame([r for r in ex.map(lambda d: day(tk, d), idx) if r]).set_index("d")
    df = df.reindex(idx)   # all sessions: shift(+-1) must not jump over skipped (half / missing) days
    df['rd'] = df.c / df.c.shift() - 1
    df['on'] = df.o.shift(-1) / df.c - 1
    df['nd'] = df.c.shift(-1) / df.c - 1
    df['ni'] = df.c.shift(-1) / df.o.shift(-1) - 1
    df = df.dropna()
    print(f"\n{tk} {len(df)} full days; corr(OIB, day return) {df.oib.corr(df.rd):+.2f}   slope t [all | <=2021 | 2022+]")
    for x in ('oib', 'oib_h'):
        for y in ('on', 'nd', 'ni'):
            per = (df, df[:'2021'], df['2022':])
            print(f"  {x:5s} -> {y}: alone " + ' | '.join(f"{ts(s[[x]].values, s[y].values):+5.1f}" for s in per)
                  + "   with day return " + ' | '.join(f"{ts(s[[x, 'rd']].values, s[y].values):+5.1f}" for s in per))
    hi = df.oib > df.oib.expanding(60).median()
    for lab, s in (('overnight every day', df.on - COST), ('overnight when OIB top half', (df.on - COST).where(hi, 0)),
                   ('overnight when OIB bottom half', (df.on - COST).where(~hi, 0))):
        print(f"  {lab:32s} " + ' | '.join(f"{x.mean() * 252 * 100:+5.1f}%/yr Shp {x.mean() / x.std() * 252 ** .5:+.2f}" for x in (s, s[:'2021'], s['2022':])))
