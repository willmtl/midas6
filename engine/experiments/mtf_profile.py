"""Follow-up to mtf_sweep_reclaim.py (Tom Vorwald, YouTube 7vVlKQRJ4lE): the parts that test was missing.
 1-minute  - the same reclaim / acceptance setups at the prior day's low / high, on QQQ / SPY 1-minute closes.
 value area - prior day's volume profile (1-minute bars, each bar's volume spread evenly over its range, bins 0.05% of
              price), 70% value area grown out from the point of control. Reclaim / acceptance at VAL / VAH, and the
              80% rule (open outside value, two 30-minute closes back inside: trade to the other edge, else the close).
 shape      - prior day's profile shape by where the point of control sits in the day's range: P (top third),
              b (bottom third), D. Next day open-to-close by shape, and every setup split by it.
 DAX        - the video's market: DAX index 5-minute bars (EODHD, 2021+, no volume, so the profile is time at price,
              which is the original market profile), Xetra 09:00-17:30, entries before 16:30.
 footprint  - (argv 'footprint') QQQ 5-minute prior-day low / high reclaims: Polygon trades from the sweep to the reclaim
              (last 30 minutes at most), tick-rule delta of the trades beyond the level. Absorption = aggressive selling
              below the low (delta < 0) that still got reclaimed. Reclaim return split by that delta.
1x, 1 bp a side, out at the close, entries before 15:00 (US). Halves <2021 | 2021+ (DAX: <2024 | 2024+).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/mtf_profile.py [footprint]"""
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.orb import bars5

COST = 1e-4


def bars1(tk):
    out = []
    for m in pd.period_range('2017-01', '2026-12', freq='M'):
        a, b = m.start_time.date(), min(m.end_time.date(), pd.Timestamp.today().date() - pd.Timedelta(days=1))
        if a > b:
            continue
        def build(a=a, b=b):
            df = pd.DataFrame(data._polygon(f"/v2/aggs/ticker/{tk}/range/1/minute/{a}/{b}", adjusted="false", limit=50000))
            df.index = pd.to_datetime(df.t, unit='ms', utc=True).dt.tz_convert('America/New_York')
            return df.rename(columns={'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close'})[['open', 'high', 'low', 'close', 'v']]
        out.append(data._cached(f"bars1m_m/{tk}/{m}" + (f"_{b}" if b < m.end_time.date() else ""), build).between_time('09:30', '15:59'))
    return pd.concat(out)


def dax5():
    out = []
    for y in range(2021, 2027):
        def build(y=y):
            f, t = pd.Timestamp(f'{y}-01-01', tz='UTC'), min(pd.Timestamp(f'{y + 1}-01-01', tz='UTC'), pd.Timestamp.now(tz='UTC').normalize())
            df = pd.DataFrame(data._eodhd('intraday/GDAXI.INDX', interval='5m', **{'from': int(f.timestamp()), 'to': int(t.timestamp())}))
            df.index = pd.to_datetime(df.timestamp, unit='s', utc=True).dt.tz_convert('Europe/Berlin')
            return df[['open', 'high', 'low', 'close']].assign(v=1.0)   # index: time at price
        out.append(data._cached(f"dax5m_y/{y}", build, final=y < 2026))
    return pd.concat(out).dropna().between_time('09:00', '17:25')


def profile(g):
    """(VAL, VAH, POC, shape) of one session."""
    w = g.open.iloc[0] * 5e-4
    base = g.low.min()
    k0 = ((g.low.values - base) / w).astype(int); k1 = ((g.high.values - base) / w).astype(int)
    vol = np.zeros(k1.max() + 1)
    for a, b, v in zip(k0, k1, g.v.values):
        vol[a:b + 1] += v / (b - a + 1)
    poc = lo = hi = int(vol.argmax()); acc, tot = vol[poc], vol.sum()
    while acc < .7 * tot:
        up = vol[hi + 1] if hi + 1 < len(vol) else -1
        dn = vol[lo - 1] if lo > 0 else -1
        if up >= dn:
            hi += 1; acc += up
        else:
            lo -= 1; acc += dn
    p = base + (poc + .5) * w
    pos = (p - g.low.min()) / (g.high.max() - g.low.min())
    return base + lo * w, base + (hi + 1) * w, p, 'P' if pos > 2 / 3 else 'b' if pos < 1 / 3 else 'D'


def first(mask, start=0):
    i = np.flatnonzero(mask[start:])
    return start + i[0] if len(i) else None


def sweep(g, lvl, low, cut):
    """low level (support): reclaim = trade below then close back above (long); accept = two closes below (short).
    A high level is the mirror image (prices negated). Returns {setup: (return, sweep bar, reclaim bar)}."""
    sg = 1 if low else -1
    o, lo, cl, L = sg * g.open.values[0], sg * (g.low if low else g.high).values, sg * g.close.values, sg * lvl
    c, last, out = cl[-1], int((g.index.strftime('%H:%M') < cut).sum()), {}
    if o <= L:
        return out
    s = first(lo < L)
    if s is not None and s < last:
        r = first(cl > L, s)
        if r is not None and r < last:
            out['reclaim'] = (sg * (c / cl[r] - 1) - 2 * COST, s, r)   # ratios of negated prices are the real ratios
    a = first((cl[1:] < L) & (cl[:-1] < L))
    if a is not None and a + 1 < last:
        out['accept'] = (sg * (1 - c / cl[a + 1]) - 2 * COST, a, a + 1)
    return out


def eighty(g, val, vah, cut):
    o = g.open.iloc[0]
    if val <= o <= vah:
        return None
    h = g.close.resample('30min', label='right').last().dropna()
    inside = ((h > val) & (h < vah)).values
    j = first(inside[1:] & inside[:-1])
    if j is None or h.index[j + 1].strftime('%H:%M') > cut:
        return None
    t, e = h.index[j + 1], h.iloc[j + 1]
    rest = g[g.index >= t]
    if o < val:
        hit = rest.high >= vah
        x = vah if hit.any() else g.close.iloc[-1]
        return x / e - 1 - 2 * COST
    hit = rest.low <= val
    x = val if hit.any() else g.close.iloc[-1]
    return 1 - x / e - 2 * COST


def run(b, cut):
    days = {d: g for d, g in b.groupby(b.index.date) if len(g) >= 20}
    keys = sorted(days)
    closes = pd.Series({d: days[d].close.iloc[-1] for d in keys})
    up = closes > closes.rolling(50).mean()
    rows, ctx = {}, {}
    for p, d in zip(keys, keys[1:]):
        gp, g = days[p], days[d]
        val, vah, poc, shape = profile(gp)
        r = {'next day O-C': g.close.iloc[-1] / g.open.iloc[0] - 1}
        for name, lvl, low in (('PDL', gp.low.min(), True), ('PDH', gp.high.max(), False), ('VAL', val, True), ('VAH', vah, False)):
            for k, v in sweep(g, lvl, low, cut).items():
                r[f'{k} {name}'] = v[0]
        r['80% rule'] = eighty(g, val, vah, cut)
        rows[d] = r; ctx[d] = (shape, up[p])
    df = pd.DataFrame(rows).T.astype(float)
    df.index = pd.to_datetime(df.index)
    return df, pd.DataFrame(ctx, index=['shape', 'up']).T.reindex(df.index.date).set_axis(df.index)


def line(x):
    x = x.dropna()
    if len(x) < 5:
        return f"n {len(x):4d}"
    ex = x.sort_values().iloc[:-5]
    return (f"n {len(x):4d} {x.mean() * 1e4:+6.1f}bp t {x.mean() / x.std() * np.sqrt(len(x)):+4.1f} "
            f"win {(x > 0).mean():.0%} ex-top5 {ex.mean() * 1e4:+6.1f}bp")


def report(name, df, ctx, split):
    a, z = df.index < split, df.index >= split
    print(f"\n{name} {df.index[0].date()}..{df.index[-1].date()}  (halves at {split})")
    for k in df.columns:
        print(f"  {k:16s} all   | {line(df[k][a])} | {line(df[k][z])}")
        for lab, m in [(s, ctx['shape'] == s) for s in 'PbD'] + [('>50d', ctx['up'] == True), ('<50d', ctx['up'] == False)]:
            print(f"  {'':16s} {lab:5s} | {line(df[k][a & m])} | {line(df[k][z & m])}")


def footprint(tk='QQQ'):
    b = bars5(tk)
    days = {d: g for d, g in b.groupby(b.index.date)}
    keys = sorted(days)
    ev = []
    for p, d in zip(keys, keys[1:]):
        g = days[d]
        if len(g) < 70 or g.index[0].strftime('%H:%M') != '09:30':
            continue
        for lvl, low in ((days[p].low.min(), True), (days[p].high.max(), False)):
            x = sweep(g, lvl, low, '15:00').get('reclaim')
            if x:
                t1 = g.index[x[2]] + pd.Timedelta(minutes=5)
                ev.append((d, low, lvl, max(g.index[x[1]], t1 - pd.Timedelta(minutes=30)), t1, x[0]))

    def one(e):
        d, low, lvl, t0, t1, ret = e
        def build():
            tr = pd.DataFrame(data._polygon(f"/v3/trades/{tk}", limit=50000, order='asc', sort='timestamp',
                                            **{'timestamp.gte': t0.value, 'timestamp.lt': t1.value}))
            if tr.empty:
                return pd.DataFrame({'vol': [0], 'vol_beyond': [0], 'delta_beyond': [0]})
            px, sz = tr.price.values, tr['size'].values
            s = np.sign(np.diff(px, prepend=px[0]))
            s = pd.Series(s).replace(0, np.nan).ffill().fillna(0).values   # shortcut: tick rule, not quote (Lee-Ready) signing
            beyond = px < lvl if low else px > lvl
            return pd.DataFrame({'vol': [sz.sum()], 'vol_beyond': [sz[beyond].sum()], 'delta_beyond': [(s * sz)[beyond].sum()]})
        f = data._cached(f"fp_ev/{tk}/{t0.value}_{int(low)}", build)
        return dict(day=d, side='PDL' if low else 'PDH', ret=ret, **f.iloc[0].to_dict())

    with ThreadPoolExecutor(8) as ex:
        df = pd.DataFrame(list(ex.map(one, ev)))
    df.index = pd.to_datetime(df.day)
    df['nd'] = df.delta_beyond / df.vol_beyond.where(df.vol_beyond > 0)
    df['absorb'] = np.where(df.side == 'PDL', df.nd < 0, df.nd > 0)   # aggression into the sweep that failed
    a, z = df.index < '2021', df.index >= '2021'
    print(f"\nfootprint {tk} 5-minute reclaims, {len(df)} events")
    for side in ('PDL', 'PDH'):
        s = df.side == side
        print(f"  reclaim {side} all        | {line(df.ret[a & s])} | {line(df.ret[z & s])}")
        for lab, m in (('absorption', df.absorb), ('no absorption', ~df.absorb)):
            print(f"  {'':11s} {lab:13s} | {line(df.ret[a & s & m])} | {line(df.ret[z & s & m])}")
        ds = df[s]
        q, ab, ia = ds.nd.abs().rank(pct=True).values, ds.absorb.values, ds.index < '2021'
        for lab, m in (('strong |delta|', q > 2 / 3), ('weak |delta|', q < 1 / 3)):   # absorption events only, by size
            print(f"  {'':11s} {lab:13s} | {line(ds.ret[ia & m & ab])} | {line(ds.ret[~ia & m & ab])}")

if __name__ == '__main__':
    if 'footprint' in sys.argv:
        footprint()
    else:
        for tk in ('QQQ', 'SPY'):
            report(f"{tk} 1-minute", *run(bars1(tk), '15:00'), '2021')
        report("DAX 5-minute (time at price profile)", *run(dax5(), '16:30'), '2024')
