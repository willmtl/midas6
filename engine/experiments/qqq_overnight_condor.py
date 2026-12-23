"""Overnight option carry on QQQ: a defined-risk iron condor (short ~0.20-delta put and call, long ~0.05-delta wings)
sold at the close mark (15:50 / 15:55) and bought back at the next session's first marks (09:35 / 09:45), against the
same structure opened at 09:45 and closed at 15:55 within that next session. Expiry = first listed expiration after the
next session (no expiry overnight or intraday). ThetaData 5-minute NBBO (chain_5m); deltas from mid IV on the parity
forward. Executable = sell at bid / buy at ask; mid = both at mid. P&L in % of max risk (wider wing - mid credit),
t clustered by trade (one per session). Every --every-th session from --start;
--cached: only session pairs whose chain_5m files are already cached (any expiry after the next session)."""
import os
import argparse
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.intraday import frame


def legs(g, t):
    """Condor strikes at mark t: short ~0.20 delta, long ~0.05 delta beyond it, per right."""
    x = g[g.t == t]
    if x.empty:
        return None
    S, T, r = x.S.iloc[0], x['T'].iloc[0], x.r.iloc[0]
    out = {}
    for right, b, a, sgn in (('P', 'Pb', 'Pa', -1), ('C', 'Cb', 'Ca', 1)):
        y = x[(x.strike - S) * sgn > 0]
        if len(y) < 3:
            return None
        iv = vol.implied_vol(((y[b] + y[a]) / 2).to_numpy(), S, y.strike.to_numpy(), T, right, r)
        d = np.abs(vol.bs_delta(S, y.strike.to_numpy(), T, np.nan_to_num(iv, nan=0.3), right, r))
        ks = y.strike.to_numpy()[np.argmin(np.abs(d - 0.20))]
        far = (y.strike.to_numpy() - ks) * sgn > 0
        if not far.any():
            return None
        kl = y.strike.to_numpy()[far][np.argmin(np.abs(d[far] - 0.05))]
        out[right] = (ks, kl)
    return out


def price(g, t, lg):
    """(credit at bid/ask, credit at mid, debit to close at ask/bid, debit at mid, avg leg spread) for the condor at t."""
    x = g[g.t == t].set_index('strike')
    try:
        q = [(x.at[k, right + 'b'], x.at[k, right + 'a'], s) for right in 'PC' for k, s in zip(lg[right], (1, -1))]
    except KeyError:
        return None
    sell = sum(s * (b if s > 0 else a) for b, a, s in q)        # open: sell shorts at bid, buy wings at ask
    buy = sum(s * (a if s > 0 else b) for b, a, s in q)         # close: buy shorts at ask, sell wings at bid
    mid = sum(s * (b + a) / 2 for b, a, s in q)
    return sell, buy, mid


def trade(g0, t0, g1, t1, lg=None):
    lg = lg or legs(g0, t0)
    if lg is None:
        return None
    o, c = price(g0, t0, lg), price(g1, t1, lg)
    if o is None or c is None:
        return None
    risk = max(lg['P'][0] - lg['P'][1], lg['C'][1] - lg['C'][0]) - o[2]
    if risk <= 0:
        return None
    return dict(exe=(o[0] - c[1]) / risk, mid=(o[2] - c[2]) / risk, cost=((o[2] - o[0]) + (c[1] - c[2])) / risk,
                width=lg['P'][0] - lg['P'][1], credit=o[2])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--start', default='2023-01-01')
    ap.add_argument('--every', type=int, default=1)
    ap.add_argument('--limit', type=int, default=0)
    ap.add_argument('--cached', action='store_true')
    a = ap.parse_args()
    days = pd.DatetimeIndex(data.bars('QQQ', start='2019-12-01').index).normalize()
    days = days[days >= a.start]
    rows = []
    pairs = list(zip(days[:-2], days[1:-1]))[::a.every]
    if a.limit:
        pairs = pairs[:a.limit]
    have = {}
    for f in (data.ROOT / 'chain5m' / 'QQQ').glob('*.parquet'):
        d, e = (pd.Timestamp(s) for s in f.stem.split('_'))
        have.setdefault(d, []).append(e)
    if a.cached:                                               # shortcut: only pairs already cached (mostly 7-10 DTE, 2020-22); a fetch takes ~40 s
        pairs = [(d0, d1) for d0, d1 in zip(days[:-1], days[1:]) if set(have.get(d0, [])) & {e for e in have.get(d1, []) if e > d1}]
    for n, (d0, d1) in enumerate(pairs):
        g0 = g1 = None
        exps = sorted(set(have.get(d0, [])) & {e for e in have.get(d1, []) if e > d1}) if a.cached else days[days > d1][:4]
        for e in exps:                                         # first listed expiration after the next session
            try:
                g0 = frame('QQQ', d0, e)
                g1 = frame('QQQ', d1, e) if g0 is not None else None
            except Exception as ex:                             # noqa: BLE001  fetch errors: try the next date
                print('fetch fail', d0.date(), e.date(), repr(ex)[:200]); g0 = None
            if g0 is not None and g1 is not None:
                break
        if g0 is None or g1 is None:
            continue
        r = dict(d=d1, exp=e)
        for name, (ga, ta, gb, tb) in {'on 1555-0945': (g0, '15:55', g1, '09:45'), 'on 1550-0945': (g0, '15:50', g1, '09:45'),
                                       'on 1555-0935': (g0, '15:55', g1, '09:35'), 'on 1555-1000': (g0, '15:55', g1, '10:00'),
                                       'day 0945-1555': (g1, '09:45', g1, '15:55')}.items():
            x = trade(ga, ta, gb, tb)
            if x:
                r |= {f'{name} {k}': v for k, v in x.items()}
        rows.append(r)
        if n % 50 == 0:
            print(n, len(pairs), d1.date(), flush=True)
    df = pd.DataFrame(rows).set_index('d')
    _dst = data.ROOT / f"qqq_overnight_condor{'_cached' if a.cached else ''}.csv"
    _tmp = str(_dst) + ".tmp"
    df.to_csv(_tmp)
    os.replace(_tmp, _dst)
    print(f'{len(df)} sessions, expiry days after entry median {(df.exp - df.index).dt.days.median():.0f}')
    print('| leg | n | exe mean % | t | hit % | worst % | mid mean % | t mid | spread cost % | width $ | credit $ |')
    print('|---|---|---|---|---|---|---|---|---|---|---|')
    for name in ('on 1555-0945', 'on 1550-0945', 'on 1555-0935', 'on 1555-1000', 'day 0945-1555'):
        e, m = df[f'{name} exe'].dropna(), df[f'{name} mid'].dropna()
        print(f"| {name} | {len(e)} | {e.mean() * 100:.2f} | {e.mean() / e.std() * len(e) ** .5:.1f} | {(e > 0).mean() * 100:.0f} | "
              f"{e.min() * 100:.1f} | {m.mean() * 100:.2f} | {m.mean() / m.std() * len(m) ** .5:.1f} | "
              f"{df[f'{name} cost'].mean() * 100:.2f} | {df[f'{name} width'].mean():.2f} | {df[f'{name} credit'].mean():.2f} |")
    print('\nby year, exe mean % (mid mean %):')
    for name in ('on 1555-0945', 'day 0945-1555'):
        y = df.groupby(df.index.year)[[f'{name} exe', f'{name} mid']].mean() * 100
        print(name, ' '.join(f'{i}: {r.iloc[0]:.2f} ({r.iloc[1]:.2f})' for i, r in y.iterrows()))


if __name__ == '__main__':
    main()
