"""ADR rules (pasted trader guide, 2026-12-18) on the top-200 dollar-volume US stocks of each January, Polygon 15-minute
regular-session bars 2017-2026, ADR = 14-day mean high-low (prior days). 1 projection: how often the day's range reaches
k x ADR, and the high reaches the 10:00 low + 1 ADR; 2 exhaustion: new-high / new-low breakouts from 10:00 on, by range
already used, return to the close (t clustered by day); 3 ADR% filter: first new-high breakout per stock-day held to the
close, by ADR%; 4 stops at k x ADR on the same trades, equal-dollar vs 1/ADR% weights.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/adr_rules.py"""
import concurrent.futures as cf
import numpy as np
import pandas as pd
from engine import data

TOP, NS = 200, 26   # 26 15-minute slots 09:30-16:00
ERAS = (('2017', '2020'), ('2021', '2023'), ('2024', '2026'))


def members(year):   # same as breadth_washout.py
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:TOP]]


def m15(tk, y):
    def build():
        rows = data._polygon(f"/v2/aggs/ticker/{tk}/range/15/minute/{y}-01-01/{y}-12-31", adjusted="true", limit=50000)
        return pd.DataFrame(rows or [], columns=list('tohlc'))[list('tohlc')]
    return data._cached(f"m15/{tk}_{y}", build, final=int(y) < pd.Timestamp.now(tz="America/New_York").year)   # current year is partial


def one(tk, y):
    """Events of one stock-year. shortcut: ADR warms up inside the year (first 14 sessions dropped)."""
    b = m15(tk, y)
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
    dh, dl, dc = H.max(1), L.min(1), C[:, -1]
    adr = pd.Series(dh - dl).rolling(14).mean().shift(1).values
    adrp = adr / np.r_[np.nan, dc[:-1]]
    cH, cL = np.maximum.accumulate(H, 1), np.minimum.accumulate(L, 1)
    rng = (dh - dl) / adr
    proj = pd.DataFrame({'day': days, 'rng': rng, 'hit': dh >= cL[:, 1] + adr})[~np.isnan(adr)]
    ev = []
    for side, new, ext in ((1, H[:, 1:] > cH[:, :-1], (dh[:, None] - cH) / adr[:, None]),
                           (-1, L[:, 1:] < cL[:, :-1], (cL - dl[:, None]) / adr[:, None])):
        new = np.c_[np.zeros(len(days), bool), new]
        new[:, :2] = new[:, 23:] = False   # entries on the 10:00 .. 15:30 bar closes
        new &= ~np.isnan(adr)[:, None]
        d, s = np.nonzero(new)
        ev.append(pd.DataFrame({'day': days[d], 'side': side, 's': s, 'used': ((cH - cL) / adr[:, None])[d, s],
                                'ret': side * (dc[d] / C[d, s] - 1), 'ext': ext[d, s], 'adrp': adrp[d]}))
    ev = pd.concat(ev)
    # first long breakout per day, with stops at k x ADR checked on later bars' lows (fill at stop or a worse open)
    d, s = np.nonzero(np.c_[np.zeros(len(days), bool), H[:, 1:] > cH[:, :-1]] & (np.arange(NS) >= 2) & (np.arange(NS) <= 22)
                      & ~np.isnan(adr)[:, None])
    first = np.r_[True, d[1:] != d[:-1]]
    d, s = d[first], s[first]
    tr = pd.DataFrame({'day': days[d], 'adrp': adrp[d]})
    later = np.arange(NS) > s[:, None]
    for k in (0.1, 0.25, 0.5, 1.0, None):
        if k is None:
            tr['none'] = dc[d] / C[d, s] - 1
            continue
        stop = C[d, s] - k * adr[d]
        hit = later & (L[d] <= stop[:, None])
        j = hit.argmax(1)
        px = np.where(hit.any(1), np.minimum(O[d, j], stop), dc[d])
        tr[f'k{k}'], tr[f'out{k}'] = px / C[d, s] - 1, hit.any(1)
    return proj, ev, tr


def tstat(x, day):
    m = x.groupby(day).mean()
    return m.mean() / m.std() * np.sqrt(len(m))


def run():
    jobs = [(tk, y) for y in range(2017, 2027) for tk in members(y)]
    with cf.ThreadPoolExecutor(8) as ex:
        res = [r for r in ex.map(lambda a: one(*a), jobs) if r is not None]
    P, E, T = (pd.concat([r[i] for r in res], ignore_index=True) for i in range(3))
    print(f"{len(res)} stock-years, {len(P)} stock-days, {len(E)} breakouts, {len(T)} first-breakout trades\n")

    print("== 1 projection: share of days the range reaches k x ADR ==")
    print(pd.DataFrame({e: {k: (P.rng[(P.day >= e[0]) & (P.day <= e[1] + '-12-31')] >= k).mean() * 100
                            for k in (0.5, 0.75, 1.0, 1.25, 1.5)} for e in ERAS + (('2017', '2026'),)}).round(1).to_string())
    print(f"median range/ADR {P.rng.median():.2f}; high reaches the 10:00 low + 1 ADR on {P.hit.mean() * 100:.1f}% of days\n")

    for a, z in ERAS + (('2017', '2026'),):
        e = E[(E.day >= a) & (E.day <= z + '-12-31')]
        print(f"== 2 exhaustion {a}-{z}: breakout (new high long / new low short) held to the close, by range used ==")
        rows = {}
        for (side, b), x in e.groupby(['side', pd.cut(e.used, [0, .5, .8, 1, 1.3, 99])], observed=True):
            rows[(side, str(b))] = {'n': len(x), 'ret_bps': x.ret.mean() * 1e4, 't': tstat(x.ret, x.day),
                                    'more_ADR': x.ext.mean(), 'slot': x.s.mean()}
        print(pd.DataFrame(rows).T.round(2).to_string(), "\n")

    for a, z in ERAS + (('2017', '2026'),):
        t = T[(T.day >= a) & (T.day <= z + '-12-31')]
        print(f"== 3 ADR% filter {a}-{z}: first new-high breakout held to the close ==")
        rows = {}
        for b, x in t.groupby(pd.cut(t.adrp * 100, [0, 2, 3, 4, 6, 99]), observed=True):
            dm = x.groupby('day').none.mean()
            rows[str(b)] = {'n': len(x), 'ret_bps': x.none.mean() * 1e4, 'in_ADR': (x.none / x.adrp).mean(),
                            't': tstat(x.none, x.day), 'book_sharpe': dm.mean() / dm.std() * np.sqrt(252)}
        print(pd.DataFrame(rows).T.round(2).to_string(), "\n")

    print("== 4 stops on the same trades, all years and by era: mean bps, stop-out %, daily book Sharpe ==")
    w = 1 / T.adrp
    for a, z in ERAS + (('2017', '2026'),):
        m = (T.day >= a) & (T.day <= z + '-12-31')
        rows = {}
        for k in ('k0.1', 'k0.25', 'k0.5', 'k1.0', 'none'):
            x = T.loc[m, k]
            eq = x.groupby(T.day[m]).mean()
            iv = (x * w[m]).groupby(T.day[m]).sum() / w[m].groupby(T.day[m]).sum()
            rows[k] = {'ret_bps': x.mean() * 1e4, 'stopped_%': T.loc[m, 'out' + k[1:]].mean() * 100 if k != 'none' else 0,
                       'sharpe_eq$': eq.mean() / eq.std() * np.sqrt(252), 'sharpe_1/ADR%': iv.mean() / iv.std() * np.sqrt(252)}
        print(a, z)
        print(pd.DataFrame(rows).T.round(2).to_string(), "\n")


if __name__ == '__main__':
    run()
