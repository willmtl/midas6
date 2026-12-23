"""No upper wick (close at/near the high) candles: does the move continue? 2026-12-19 question.
Polygon 15-minute bars (m15 cache of adr_rules.py: top-200 dollar-volume stocks of each January + SPY/QQQ/IWM, 2017-2026).
1 intraday: green 15-min bar closing in the top of its range (wick = (high-close)/(high-low) bucket), bar range >= the
  ticker-year median; return from the bar close to the next bar close and to the day close, minus the mean of all bars at
  the same slot (removes the slot drift), t clustered by day. Mirror: red bar closing at its low (no lower wick).
2 daily: day candles built from the same bars, green + wick bucket, close-to-close 3/10/40 sessions minus all days.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/no_top_wick.py"""
import concurrent.futures as cf
from pathlib import Path
import numpy as np
import pandas as pd
from engine import data

NS = 26
ETFS = ('SPY', 'QQQ', 'IWM')
ERAS = (('2017', '2020'), ('2021', '2023'), ('2024', '2026'))
BINS = [-1e-9, 1e-9, .1, .25, .5, 1.0001]
LABS = ['0 exact', '0-10%', '10-25%', '25-50%', '50%+']


def wick_bucket(w):
    return pd.cut(w, BINS, labels=LABS)


def one(path):
    tk, y = path.stem.rsplit('_', 1)
    b = pd.read_parquet(path)
    if len(b) < 2000:
        return None
    ts = pd.to_datetime(b.t, unit='ms', utc=True).dt.tz_convert('America/New_York')
    mins = ts.dt.hour * 60 + ts.dt.minute - 570
    b = b.assign(day=ts.dt.normalize().dt.tz_localize(None), s=mins // 15)[(mins >= 0) & (mins < 390)]
    g = {k: b.pivot_table(index='day', columns='s', values=k).reindex(columns=range(NS)) for k in 'ohlc'}
    ok = g['c'].notna().sum(1) >= 20
    C = g['c'][ok].ffill(axis=1).bfill(axis=1)
    O, H, L = (g[k][ok].fillna(C) for k in 'ohl')
    days, O, H, L, C = C.index, O.values, H.values, L.values, C.values
    dc = C[:, -1]
    rng = H - L
    big = rng >= np.nanmedian(rng[rng > 0])
    r_next = np.c_[C[:, 1:] / C[:, :-1] - 1, np.full(len(days), np.nan)]
    r_eod = dc[:, None] / C - 1
    hh_next = np.c_[H[:, 1:] > H[:, :-1], np.zeros(len(days), bool)]
    # same-slot baseline from every bar of this ticker-year
    base_next, base_eod = np.nanmean(r_next, 0), np.nanmean(r_eod, 0)
    ev = []
    for side, body, wick in ((1, C > O, (H - C) / np.where(rng > 0, rng, np.nan)),
                             (-1, C < O, (C - L) / np.where(rng > 0, rng, np.nan))):
        m = body & big
        m[:, 0] = m[:, NS - 1:] = False   # 09:45 .. 15:30 bar closes (skip the open bar and the last bar)
        d, s = np.nonzero(m)
        ev.append(pd.DataFrame({'tk': tk, 'day': days[d], 's': s, 'side': side, 'w': wick[d, s],
                                'nx': side * (r_next[d, s] - base_next[s]), 'eod': side * (r_eod[d, s] - base_eod[s]), 'raw': r_eod[d, s],
                                'hh': hh_next[d, s] if side == 1 else (L[d, np.minimum(s + 1, NS - 1)] < L[d, s])}))
    # running daily candle at each bar close: day open .. running high/low .. this close
    cH, cL = np.maximum.accumulate(H, 1), np.minimum.accumulate(L, 1)
    crng = cH - cL
    run = []
    for side, body, wick in ((1, C > O[:, :1], (cH - C) / np.where(crng > 0, crng, np.nan)),
                             (-1, C < O[:, :1], (C - cL) / np.where(crng > 0, crng, np.nan))):
        m = body.copy()
        m[:, 0] = m[:, NS - 1:] = False
        d, s = np.nonzero(m)
        run.append(pd.DataFrame({'tk': tk, 'day': days[d], 's': s, 'side': side, 'w': wick[d, s],
                                 'move': side * (C[d, s] / O[d, 0] - 1), 'eod': side * (r_eod[d, s] - base_eod[s]), 'raw': r_eod[d, s]}))
    # daily candles
    do, dh, dl = O[:, 0], H.max(1), L.min(1)
    dr = dh - dl
    day = pd.DataFrame({'tk': tk, 'day': days, 'o': do, 'h': dh, 'l': dl, 'c': dc, 'big': dr >= np.nanmedian(dr)})
    grid = (pd.DataFrame({'day': np.repeat(days, NS), 's': np.tile(np.arange(NS), len(days)), 'spy': r_eod.ravel()})
            if tk == 'SPY' else None)
    return pd.concat(ev), day, pd.concat(run), grid


def tstat(x, day):
    """t of the pooled mean, standard error clustered by day."""
    u = (x - x.mean()).groupby(day).sum()
    return x.mean() / (np.sqrt((u ** 2).sum()) / len(x))


def table(ev, col):
    """Pooled mean (bp) and day-clustered t, overall and by era."""
    rows = []
    for lab, e in ev.groupby('wb', observed=True):
        rows.append({'wick': lab, 'n': len(e), f'{col} bp': e[col].mean() * 1e4, 't': tstat(e[col], e.day),
                     **{f'{a[2:]}-{b[2:]}': e[col][(e.day >= a) & (e.day <= b + '-12-31')].mean() * 1e4 for a, b in ERAS}})
    return pd.DataFrame(rows).round(2)


def spy_adj(e, spy):
    """Stock move to the close minus SPY's over the same bars (signed by side): removes the market day."""
    r = e.merge(spy, on=['day', 's'], how='left')
    return r.assign(vs_spy=r.side * (r.raw - r.spy))


def run():
    files = sorted(Path(data.ROOT, 'm15').glob('*.parquet'))
    with cf.ProcessPoolExecutor(8) as ex:
        out = [r for r in ex.map(one, files, chunksize=20) if r is not None]
    ev = pd.concat([o[0] for o in out], ignore_index=True)
    ev['wb'] = wick_bucket(ev.w)
    sp = pd.concat([o[3] for o in out if o[3] is not None])
    for name, e in (('stocks', ev[~ev.tk.isin(ETFS)]), ('SPY/QQQ/IWM', ev[ev.tk.isin(ETFS)])):
        for side, lab in ((1, 'GREEN bar, upper wick bucket (signed: + = continues up)'),
                          (-1, 'RED bar, lower wick bucket (signed: + = continues down)')):
            x = e[e.side == side]
            print(f'\n=== {name} 15-min {lab}')
            print('next 15-min bar, excess vs same slot:')
            print(table(x, 'nx').to_string(index=False))
            print('to the day close, excess vs same slot:')
            print(table(x, 'eod').to_string(index=False))
            if name == 'stocks':
                print('to the day close, minus SPY over the same bars:')
                print(table(spy_adj(x, sp), 'vs_spy').to_string(index=False))
            print('P(next bar extends the high/low):', x.groupby('wb', observed=True).hh.mean().round(3).to_dict())
        x = e[(e.side == 1) & (e.w <= .1)]
        print(f'{name} green no-top-wick to close by time of day (bp):',
              x.groupby(pd.cut(x.s, [0, 2, 6, 14, 20, 25], labels=['10:00', '10:30-11:30', '11:45-13:45', '14:00-15:15', '15:30']),
                        observed=True).eod.agg(lambda v: round(v.mean() * 1e4, 1)).to_dict())

    del ev, e, x
    rd = pd.concat([o[2] for o in out], ignore_index=True)
    rd['wb'] = wick_bucket(rd.w)
    for name, e in (('stocks', rd[~rd.tk.isin(ETFS)]), ('SPY/QQQ/IWM', rd[rd.tk.isin(ETFS)])):
        for side, lab in ((1, 'UP so far, running daily candle upper wick (+ = continues up)'),
                          (-1, 'DOWN so far, running daily candle lower wick (+ = continues down)')):
            x = e[e.side == side]
            print(f'\n=== {name} {lab}: bar close to the day close, excess vs same slot')
            print(table(x, 'eod').to_string(index=False))
            if name == 'stocks':
                print('minus SPY over the same bars:')
                print(table(spy_adj(x, sp), 'vs_spy').to_string(index=False))
            x = x[x.w <= .1]
            print('  wick <= 10% by time of day (bp):', x.groupby(pd.cut(x.s, [0, 2, 6, 14, 20, 25],
                  labels=['10:00', '10:30-11:30', '11:45-13:45', '14:00-15:15', '15:30']), observed=True)
                  .eod.agg(lambda v: round(v.mean() * 1e4, 1)).to_dict())
            print('  wick <= 10% by move so far (bp):', x.groupby(pd.cut(x.move, [0, .005, .01, .02, .04, 1]), observed=True)
                  .eod.agg(lambda v: round(v.mean() * 1e4, 1)).to_dict())
    del rd, e, x
    # daily candles: forward 3/10/40 close-to-close minus all days of the same ticker
    dd = pd.concat([o[1] for o in out]).drop_duplicates(['tk', 'day']).sort_values(['tk', 'day']).reset_index(drop=True)
    si = dd.day.map({d: i for i, d in enumerate(np.sort(dd.day.unique()))})          # session number on the union calendar
    for h in (1, 3, 10, 40):
        f = (dd.groupby('tk').c.shift(-h) / dd.c - 1).where(si.groupby(dd.tk).shift(-h) - si == h)   # not across a missing year/day
        dd[f'f{h}'] = f - f.groupby(dd.tk).transform('mean')
    rr = dd.h - dd.l

    def spaced(g, h):   # a ticker's events >= h sessions apart (overlapping 3d windows would inflate t3)
        g = g[g[f'f{h}'].notna()]
        keep, last = [], {}
        for i, tk in zip(g.index, g.tk):
            if si[i] - last.get(tk, -10 ** 9) >= h:
                keep.append(i); last[tk] = si[i]
        return g.loc[keep]
    for name, e0 in (('stocks', dd[~dd.tk.isin(ETFS)]), ('SPY/QQQ/IWM', dd[dd.tk.isin(ETFS)])):
        print(f'\n=== {name} DAILY candles (big range), forward excess vs all days of the ticker, bp')
        for side, lab in ((1, 'green, upper wick'), (-1, 'red, lower wick (signed + = continues down)')):
            e = e0[e0.big & (np.sign(e0.c - e0.o) == side)]
            w = ((e.h - e.c) if side == 1 else (e.c - e.l)) / rr[e.index]
            e = e.assign(wb=wick_bucket(w))
            print(lab)
            print(pd.DataFrame([{'wick': k, 'n': len(g), **{f'{h}d': side * g[f'f{h}'].mean() * 1e4 for h in (1, 3, 10, 40)},
                                 't1': side * tstat(g.f1.dropna(), g.day[g.f1.notna()]),
                                 't3': side * tstat(spaced(g, 3).f3, spaced(g, 3).day)}
                                for k, g in e.groupby('wb', observed=True)]).round(1).to_string(index=False))


if __name__ == '__main__':
    run()
