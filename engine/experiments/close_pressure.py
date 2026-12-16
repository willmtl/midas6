"""Closing price pressure (Bogousslavsky & Muravyev 2023, "Who trades at the close? Implications for price discovery and
liquidity"): the close is a liquidity event, and moves into the close on heavy closing volume partly revert overnight.
SPY / QQQ 5-minute bars 2017-2026 (intraday_momentum.py loader): r_last = 15:30 -> 15:55 return (known before
the market-on-close cutoff), vshare = 15:30-15:55 volume share of the day relative to its trailing 20-day mean. Next overnight (close -> next open) and next intraday
(open -> close) return regressed on r_last and r_last x high-vshare; book: at the close go against r_last when vshare is
in its trailing top tercile, exit at the open, 1 bp round trip. Mean bp, t, Sharpe [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/close_pressure.py"""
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
    if len(b) < 78:   # full sessions only
        return None
    return dict(d=d, open=b.open.iloc[0], p1530=b.close.iloc[71], p1555=b.close.iloc[-2], close=b.close.iloc[-1],
                vshare=b.volume.values[-6:-1].sum() / b.volume.values[:-1].sum())   # known at 15:55, before the MOC cutoff


def line(lab, x):   # same as intraday_momentum.py
    def one(s):
        if len(s) < 20:
            return '   n/a          '
        return f"{s.mean() * 1e4:+5.1f}bp t {s.mean() / s.std() * len(s) ** .5:+4.1f} Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    print(f"  {lab:40s} n {len(x):4d} hit {(x > 0).mean():.0%} | {one(x)} | {one(x[:'2021'])} | {one(x['2022':])}")


def tstat(x, y):
    b = np.polyfit(x, y, 1)
    e = y - np.polyval(b, x)
    return b[0] / np.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())


for tk in ('SPY', 'QQQ'):
    days = data.bars(tk, '2017-01-01').index
    with ThreadPoolExecutor(8) as ex:
        df = pd.DataFrame([r for r in ex.map(lambda d: day_row(tk, d), days) if r]).set_index('d').sort_index()
    df['rl'] = df.p1555 / df.p1530 - 1   # signal ends 15:55; the trade enters at the close
    df['ovn'] = df.open.shift(-1) / df.close - 1   # next open after a full session (a half day in between is skipped)
    df['intra'] = df.close.shift(-1) / df.open.shift(-1) - 1
    df['vrel'] = df.vshare / df.vshare.rolling(20).mean().shift()
    df = df.dropna()
    hi = df.vrel > df.vrel.expanding(60).quantile(2 / 3)   # trailing-only cut
    print(f"\n{tk} {df.index[0]:%Y-%m-%d}..{df.index[-1]:%Y-%m-%d}  last-30m volume share {df.vshare.mean():.0%}")
    for y in ('ovn', 'intra'):
        ts = ' | '.join(f"{tstat(s.rl, s[y]):+.1f}" for s in (df, df[:'2021'], df['2022':]))
        th = ' | '.join(f"{tstat(s.rl, s[y]):+.1f}" for s in (df[hi], df[hi][:'2021'], df[hi]['2022':]))
        print(f"  slope t of next {y:5s} on r_last: all days {ts}; high closing volume {th}")
    print("  book: against r_last at the close, exit at the next open   [all | <=2021 | 2022+]")
    rev = -np.sign(df.rl) * df.ovn - COST
    line('all days', rev)
    line('high closing volume', rev[hi])
    line('high closing volume, |r_last| > 0.2%', rev[hi & (df.rl.abs() > .002)])
    line('low closing volume', rev[df.vrel < df.vrel.expanding(60).quantile(1 / 3)])
