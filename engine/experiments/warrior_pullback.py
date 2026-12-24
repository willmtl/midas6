"""Ross Cameron (Warrior Trading), "Growing a $2k Account to $65,662.04 in 30 Days" (YouTube xGIa8Vg0PWM): small-cap
momentum. Five pillars: up 10%+ on the day, price $2-20, relative volume 5x+, news, float under 20M shares. Entry: the
first pullback after the opening surge, bought on the break of the prior candle's high, stop under the pullback low.
Universe: Polygon grouped daily (all tickers that traded, delisted included), letters-only tickers, split days dropped
(gap_news.panel). Candidates: open >= 10% above the prior close, open $2-20, 50-session average volume known.
Setup on 1-minute bars, 09:30-11:00 entries:
 surge     - the high since the open is at least 5% above the open.
 pullback  - one or more bars without a new high, low holding above the halfway point of open -> high.
 entry     - first bar to trade above the prior bar's high (buy stop 1 cent above it). Stop 1 cent under the pullback
             low; risk capped at 10% of the price. One trade per ticker-day (the first trigger).
 RVOL gate - volume from 04:00 to the entry bar >= the 50-session average full-day volume (far above 5x for the time of
             day; known at entry). Fetch scope: day volume >= 1x average, implied by the gate, so no selection bias.
Exits: (a) 2R target / stop / 12:00 close, (b) stop or the close (keeps the right tail), (c) = (a) with the entry minute never stopped (upper bound). A bar touching both = stop; on the
entry bar a low under the stop counts as stopped (the low may come before the entry: pessimistic).
Net = 10 bp a side; small caps often cost more (30 bp a side shown too). Splits: halves, gap, price, shares
outstanding (Polygon ticker details on that date; float itself not available) and news (Polygon news, prior 16:00 to entry).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/warrior_pullback.py"""
import json
import os
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.gap_news import panel


def bars(tk, d):
    def build():
        df = pd.DataFrame(data._polygon(f"/v2/aggs/ticker/{tk}/range/1/minute/{d}/{d}", adjusted="false", limit=50000))
        if df.empty:
            return pd.DataFrame(columns=['open', 'high', 'low', 'close', 'v'])
        df.index = pd.to_datetime(df.t, unit='ms', utc=True).dt.tz_convert('America/New_York')
        return df.rename(columns={'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close'})[['open', 'high', 'low', 'close', 'v']]
    return data._cached(f"bars1m_d/{tk}/{d}", build)


def trade(tk, d, avgvol):
    b = bars(tk, d)
    if b.empty:
        return None
    cumv = b.v.cumsum()
    g = b.between_time('09:30', '15:59')
    if len(g) < 30 or g.index[0].strftime('%H:%M') > '09:35':
        return None
    t = g.index.strftime('%H:%M')
    o, hi, lo, cl, op = g.open.iloc[0], g.high.values, g.low.values, g.close.values, g.open.values
    H, L, pb = hi[0], np.inf, 0
    for j in range(1, len(g)):
        if t[j] >= '11:00':
            return None
        if pb and H >= o * 1.05 and L > o + .5 * (H - o) and hi[j] > hi[j - 1]:
            e = max(op[j], hi[j - 1] + .01)
            stop = L - .01
            if e - stop <= 0 or (e - stop) / e > .1:
                return None
            gate = cumv.loc[:g.index[j]].iloc[-1] >= avgvol
            tgt, out = e + 2 * (e - stop), {}
            for name, use_tgt, tend, lax in (('2R', True, '12:00', False), ('close', False, '16:00', False), ('2R opt', True, '12:00', True)):
                x = None
                for k in range(j, len(g)):
                    if lo[k] <= stop and not (lax and k == j):   # opt: the entry minute never stops out (upper bound)
                        x = min(op[k], stop) if k > j else stop
                        break
                    if use_tgt and hi[k] >= tgt:
                        x = max(op[k], tgt) if k > j else tgt
                        break
                    if t[k] >= tend:
                        x = op[k]
                        break
                out[name] = (cl[-1] if x is None else x) / e - 1
                out[name + ' R'] = out[name] * e / (e - stop)
            return dict(tk=tk, date=d, time=t[j], entry=e, gate=gate, **out)
        if hi[j] > H:
            H, L, pb = hi[j], np.inf, 0
        else:
            pb, L = pb + 1, min(L, lo[j])
    return None


def shares(tk, d):
    def build():
        try:   # _polygon expects a results list; ticker details returns one dict
            r = json.loads(data._get(f"https://api.polygon.io/v3/reference/tickers/{tk}?date={d}&apiKey={os.environ['POLYGON_API_KEY']}"))['results']
        except Exception:   # 404: ticker unknown on that date
            r = {}
        return pd.DataFrame({'so': [r.get('weighted_shares_outstanding') or r.get('share_class_shares_outstanding') or np.nan]})
    return data._cached(f"tkdetail_d/{tk}/{d}", build).so.iloc[0]


def news(tk, d, time):
    def build():
        t0 = (pd.Timestamp(d) - pd.Timedelta(days=4)).strftime('%Y-%m-%d')
        r = data._polygon("/v2/reference/news", ticker=tk, limit=100, **{'published_utc.gte': t0, 'published_utc.lte': f"{d}T23:59:59Z"})
        return pd.DataFrame({'pub': [x['published_utc'] for x in r]}, dtype=str)
    n = data._cached(f"news_d/{tk}/{d}", build)
    if n.empty:
        return False
    p = pd.to_datetime(n.pub, utc=True).dt.tz_convert('America/New_York')
    d0 = pd.Timestamp(d, tz='America/New_York')
    prior = pd.bdate_range(end=d0.tz_localize(None) - pd.Timedelta(days=1), periods=1)[0]
    return bool(((p >= pd.Timestamp(prior, tz='America/New_York') + pd.Timedelta(hours=16)) &
                 (p <= d0 + pd.Timedelta(hours=int(time[:2]), minutes=int(time[3:])))).any())


def line(x):
    x = x.dropna()
    if len(x) < 5:
        return f"n {len(x):5d}"
    ex = x.sort_values().iloc[:-5]
    return (f"n {len(x):5d} {x.mean() * 1e2:+6.2f}% t {x.mean() / x.std() * np.sqrt(len(x)):+5.1f} win {(x > 0).mean():.0%} "
            f"ex-top5 {ex.mean() * 1e2:+6.2f}%")


if __name__ == '__main__':
    p = panel()
    g = p.groupby('ticker')
    p['prev'] = g.close.shift()
    p['avgvol'] = g.volume.transform(lambda v: v.shift().rolling(50, min_periods=20).mean())
    p['gapdays'] = g.date.diff().dt.days
    c = p[(p.open >= 1.1 * p.prev) & p.open.between(2, 20) & (p.gapdays <= 4) & (p.volume >= p.avgvol) & (p.avgvol > 0)]
    print(f"candidates {len(c)} ticker-days, {c.date.min().date()}..{c.date.max().date()}", flush=True)
    args = [(r.ticker, r.date.strftime('%Y-%m-%d'), r.avgvol) for r in c.itertuples()]
    with ThreadPoolExecutor(8) as ex:
        df = pd.DataFrame([x for x in ex.map(lambda a: trade(*a), args) if x])
    df = df.merge(c.assign(date=c.date.dt.strftime('%Y-%m-%d'))[['ticker', 'date', 'open', 'prev']].rename(columns={'ticker': 'tk'}), on=['tk', 'date'])
    print(f"triggered {len(df)}, RVOL gate passed {df.gate.sum()}", flush=True)
    gt = df[df.gate].copy()
    with ThreadPoolExecutor(8) as ex:
        gt['so'] = list(ex.map(lambda r: shares(r[0], r[1]), zip(gt.tk, gt.date)))
        gt['news'] = list(ex.map(lambda r: news(*r), zip(gt.tk, gt.date, gt.time)))
    gt.to_csv('engine/reports/warrior_pullback_trades.csv', index=False)
    a = pd.to_datetime(gt.date) < '2021'
    gap = gt.open / gt.prev - 1
    splits = [('all (RVOL gate)', gt.index == gt.index), ('gap 10-30%', gap < .3), ('gap 30%+', gap >= .3),
              ('price $2-10', gt.entry < 10), ('price $10-20', gt.entry >= 10),
              ('shares out < 20M', gt.so < 20e6), ('shares out >= 20M', gt.so >= 20e6), ('shares out unknown', gt.so.isna()),
              ('news', gt.news), ('no news', ~gt.news),
              ('all 5 pillars', (gt.so < 20e6) & gt.news), ('entry before 10:00', gt.time < '10:00')]
    for ex_ in ('2R', 'close'):
        for cost in (0, 10e-4, 30e-4):
            print(f"\nexit {ex_}, cost {cost * 1e4:.0f} bp a side   | <2021 | 2021+")
            r = gt[ex_] - 2 * cost
            for lab, m in splits:
                print(f"  {lab:20s} | {line(r[a & m])} | {line(r[~a & m])}")
    r = gt['2R opt']
    print(f"\nexit 2R, entry minute never stopped (optimistic bound), gross | {line(r[a])} | {line(r[~a])}")
    for lab, m in splits[:1] + splits[4:6] + splits[-2:-1]:
        print(f"  {lab:20s} | {line(r[a & m])} | {line(r[~a & m])}")
    nog = df[~df.gate]
    print(f"\nno RVOL gate (failed it), exit 2R gross | {line(nog['2R'][pd.to_datetime(nog.date) < '2021'])} | {line(nog['2R'][pd.to_datetime(nog.date) >= '2021'])}")
    for ex_ in ('2R R', 'close R'):
        q = gt[ex_].quantile([.01, .1, .5, .9, .99]).round(2).tolist()
        top = gt[ex_].sort_values(ascending=False)
        print(f"{ex_} multiples: p1/p10/p50/p90/p99 {q}; mean {gt[ex_].mean():+.3f}R; top 1% of trades = "
              f"{top.iloc[:max(1, len(top) // 100)].sum() / top.sum():.0%} of total R" if top.sum() > 0 else f"{ex_}: total R <= 0")
    gt['year'] = gt.date.str[:4]
    print("\nby year, exit 2R, gross:", gt.groupby('year')['2R'].agg(lambda x: f"{len(x)} {x.mean() * 100:+.2f}%").to_dict())
