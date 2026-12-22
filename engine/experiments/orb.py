"""r/Daytrading 5-minute opening range breakout (post 1o2o1f4; also Zarattini-Aziz 2023 "Can day trading really be
profitable?"). QQQ / SPY 5-minute bars: first bar 09:30-09:35 green -> long at the 09:35 open, red -> short, doji -> no
trade. Stop at the other end of the opening range (filled at the stop, or at the bar open if it gaps through); else out at
the 15:55 bar close. Size = 1% of equity risked on the range, leverage capped at 4x; 1 bp a side slippage. Variant 'R10':
profit target 10x the range (Zarattini's 10R). Compared with buy-and-hold on Sharpe. Columns all | <2021 | 2021+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/orb.py"""
import numpy as np
import pandas as pd
from engine import data

COST, RISK, LEV = 1e-4, .01, 4.0


def bars5(tk):
    """All regular-session 5-minute bars, fetched a quarter at a time (one Polygon range call each, cached)."""
    out = []
    for q in pd.period_range('2017-01', '2026-12', freq='Q'):
        a, b = q.start_time.date(), min(q.end_time.date(), pd.Timestamp.today().date() - pd.Timedelta(days=1))
        if a > b:
            continue
        def build(a=a, b=b):
            rows = data._polygon(f"/v2/aggs/ticker/{tk}/range/5/minute/{a}/{b}", adjusted="false", limit=50000)
            df = pd.DataFrame(rows)
            df.index = pd.to_datetime(df.t, unit='ms', utc=True).dt.tz_convert('America/New_York')
            return df.rename(columns={'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close'})[['open', 'high', 'low', 'close']]
        out.append(data._cached(f"bars5m_q/{tk}/{q}" + (f"_{b}" if b < q.end_time.date() else ""), build).between_time('09:30', '15:55'))   # a partial quarter is refetched once it grows
    return pd.concat(out)


def day_trade(g, target):
    """(direction, entry, exit, range) for one session, or None."""
    if len(g) < 70 or g.index[0].strftime('%H:%M') != '09:30':
        return None
    o = g.iloc[0]
    if o.close == o.open:
        return None
    side = 1 if o.close > o.open else -1
    entry = g.open.iloc[1]
    stop = o.low if side == 1 else o.high
    rng = abs(entry - stop)
    if rng <= 0:
        return None
    tgt = entry + side * target * rng if target else None
    for _, b in g.iloc[1:].iterrows():
        if (b.low <= stop) if side == 1 else (b.high >= stop):
            return side, entry, (min(b.open, stop) if side == 1 else max(b.open, stop)), rng
        if tgt and ((b.high >= tgt) if side == 1 else (b.low <= tgt)):
            return side, entry, (max(b.open, tgt) if side == 1 else min(b.open, tgt)), rng
    return side, entry, g.close.iloc[-1], rng


def report(name, r):
    eq = (1 + r).cumprod()
    yrs = (r.index[-1] - r.index[0]).days / 365.25
    dd = (eq / eq.cummax().clip(lower=1) - 1).min()   # base 1 at the prior close
    return f"{name:10s} CAGR {(eq.iloc[-1] ** (1 / yrs) - 1) * 100:6.1f}% Shp {r.mean() / r.std() * np.sqrt(252):5.2f} DD {dd * 100:6.1f}%"


if __name__ == '__main__':
    for tk in ('QQQ', 'SPY'):
        b = bars5(tk)
        daily = data.bars(tk, start='2016-12-01')['adj_close'].pct_change().dropna()
        for target in (None, 10):
            rows = {}
            for d, g in b.groupby(b.index.date):
                t = day_trade(g, target)
                if t is None:
                    continue
                side, e, x, rng = t
                lev = min(RISK * e / rng, LEV)
                rows[pd.Timestamp(d)] = lev * (side * (x / e - 1) - 2 * COST)
            r = pd.Series(rows).reindex(daily.index, fill_value=0.0)
            print(f"{tk} ORB {'R10' if target else 'EOD'}  trades {int((r != 0).sum())} win {(r[r != 0] > 0).mean() * 100:.0f}%")
            for part, m in (('all', slice(None)), ('<2021', slice(None, '2020-12-31')), ('2021+', slice('2021-01-01', None))):
                print('  ', report(part, r[m]), '|', report('B&H', daily[m]), '| corr', f"{r[m].corr(daily[m]):+.2f}")
