"""Low-float runners (finviz EHGO, 2026-12-23: nano cap, 1.1M float, +95% on 64x relative volume, no news, after a
1-for-16 reverse split and three registered direct offerings). What happens after a runner day, and can any side trade it?
Runner day = close >= +50% over the prior close on >= 10x the 20-session median volume, prior close >= $0.50, day dollar
volume >= $1M (a real tape, not a bad print). Universe = gap_news.panel (Polygon grouped daily 2017+, every ticker that
traded incl. delisted, unadjusted, letters only, ticker-days within 10 days of a split dropped).
Float = Polygon ticker details shares outstanding on the date (true float not available; EHGO float/shares = 0.93).
Dilution = shares outstanding 40 calendar days later vs the event date (offerings into the spike; known only afterwards).
Outcomes, all from prices known at entry: close -> next open (after hours / overnight), next open -> next close (day 2),
close -> close +1/+5/+20, next open -> close +5/+20 (short entry). A ticker that stops trading inside the window is marked
at its last close (delisting; a ticker change looks the same). Split holes inside a window void it (span guard).
Stages: `daily` (event study, shares, dilution, conditions), `intra` (1-minute: after hours, day-2 intraday shorts and
longs), `extra` (listed options on the event date, IBKR borrow today for recent runners).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/low_float_runners.py daily"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.gap_news import panel
from engine.experiments.warrior_pullback import bars, news

UP, RVOL, MIN_PX, MIN_DV = .5, 10, .5, 1e6
OUT = data.ROOT / "low_float_runners.parquet"


def details(tk, d):
    """Shares outstanding, list date, US address state, type on date d (Polygon ticker details)."""
    def build():
        try:
            r = json.loads(data._get(f"https://api.polygon.io/v3/reference/tickers/{tk}?date={d}&apiKey={os.environ['POLYGON_API_KEY']}"))['results']
        except Exception:   # 404: ticker unknown on that date
            r = {}
        return pd.DataFrame({'so': [r.get('weighted_shares_outstanding') or r.get('share_class_shares_outstanding') or np.nan],
                             'list_date': [r.get('list_date') or ''], 'state': [(r.get('address') or {}).get('state') or ''],
                             'type': [r.get('type') or ''], 'sic': [r.get('sic_description') or '']})
    return data._cached(f"tkdetail_full/{tk}/{d}", build).iloc[0]


def splits_ratio():
    def build():
        rows = data._polygon("/v3/reference/splits", **{"execution_date.gte": "2016-01-01", "limit": 1000})
        return pd.DataFrame([(r["ticker"], r["execution_date"], r["split_from"], r["split_to"]) for r in rows],
                            columns=["ticker", "date", "sfrom", "sto"])
    return data._cached("splits_ratio", build).assign(date=lambda x: pd.to_datetime(x.date))


def build_events():
    p = panel()
    end = p.date.max()
    g = p.groupby('ticker')
    p['prev'] = g.close.shift()
    p['mvol'] = g.volume.transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p['hi252'] = g.high.transform(lambda v: v.shift().rolling(252, min_periods=20).max())
    p['r_prev'] = p.prev / g.close.shift(2) - 1
    p['gapdays'] = g.date.diff().dt.days
    last, lastd = g.close.transform('last'), g.date.transform('max')
    dead = lastd < end - pd.Timedelta(days=10)
    for k in (1, 5, 20):
        fwd, span = g.close.shift(-k), (g.date.shift(-k) - p.date).dt.days
        fwd = fwd.where(span <= 1.6 * k + 5)                     # a split-dropped hole voids the window
        p[f'c{k}'] = fwd.fillna(last.where(dead & (g.date.shift(-k).isna())))
    p['o1'], p['h1'], p['l1'] = g.open.shift(-1), g.high.shift(-1), g.low.shift(-1)
    p['d1'] = g.date.shift(-1)
    p.loc[(p.d1 - p.date).dt.days > 4, ['o1', 'h1', 'l1', 'c1']] = np.nan
    ev = p[(p.close >= (1 + UP) * p.prev) & (p.volume >= RVOL * p.mvol) & (p.mvol > 0) & (p.prev >= MIN_PX)
           & (p.close * p.volume >= MIN_DV) & (p.gapdays <= 4)].copy()
    print(f"runner days {len(ev)}, {ev.date.min().date()}..{ev.date.max().date()}", flush=True)
    ev['ds'] = ev.date.dt.strftime('%Y-%m-%d')
    later = (ev.date + pd.Timedelta(days=40)).dt.strftime('%Y-%m-%d')
    with ThreadPoolExecutor(8) as ex:
        det = pd.DataFrame(list(ex.map(lambda a: details(*a), zip(ev.ticker, ev.ds))), index=ev.index)
        ev['so40'] = list(ex.map(lambda a: details(*a).so if a[1] < str(end.date()) else np.nan, zip(ev.ticker, later)))
        ev['news'] = list(ex.map(lambda a: news(a[0], a[1], '16:00'), zip(ev.ticker, ev.ds)))
    ev = pd.concat([ev, det], axis=1)
    s = splits_ratio()
    rs = s[s.sto < s.sfrom].merge(ev[['ticker', 'date']], on='ticker', suffixes=('_s', ''))
    rs = rs[((rs.date - rs.date_s).dt.days.between(0, 180))][['ticker', 'date']].drop_duplicates()
    ev = ev.merge(rs.assign(rsplit=True), on=['ticker', 'date'], how='left')
    ev['rsplit'] = ev.rsplit.fillna(False).astype(bool)
    ev.to_parquet(OUT)
    return ev


def line(x, lab):
    x = x.dropna()
    if len(x) < 10:
        return f"  {lab:34s} n {len(x):5d}"
    s = x.sort_values()
    top = s[s > s.quantile(.95)].sum() / s.sum() if s.sum() else np.nan
    trim = s.iloc[len(s) // 100: len(s) - len(s) // 100]
    return (f"  {lab:34s} n {len(x):5d} mean {x.mean() * 1e2:+6.2f}% med {x.median() * 1e2:+6.2f}% t {x.mean() / x.std() * np.sqrt(len(x)):+5.1f}"
            f" up {(x > 0).mean():.0%}  trim1% {trim.mean() * 1e2:+6.2f}%  p5 {s.quantile(.05) * 1e2:+6.1f}% p95 {s.quantile(.95) * 1e2:+6.1f}%")


def daily(ev):
    ev = ev.copy()
    ev['on'] = ev.o1 / ev.close - 1
    ev['oc2'] = ev.c1 / ev.o1 - 1
    for k in (1, 5, 20):
        ev[f'cc{k}'] = ev[f'c{k}'] / ev.close - 1
    for k in (5, 20):
        ev[f'oo{k}'] = ev[f'c{k}'] / ev.o1 - 1
    ev['ret0'] = ev.close / ev.prev - 1
    ev['gap0'] = ev.open / ev.prev - 1
    ev['clv'] = (ev.close - ev.low) / (ev.high - ev.low)
    ev['dd'] = ev.prev / ev.hi252 - 1
    ev['dil'] = ev.so40 / ev.so - 1
    ev['age'] = (ev.date - pd.to_datetime(ev.list_date, errors='coerce')).dt.days
    ev['cap'] = ev.so * ev.prev
    IS = ev.date < '2022'
    print(f"\nevents {len(ev)}: IS 2017-2021 {IS.sum()}, OOS 2022+ {(~IS).sum()}; shares known {ev.so.notna().mean():.0%}")
    print("shares out quantiles (M):", (ev.so.quantile([.1, .25, .5, .75, .9]) / 1e6).round(1).tolist())
    print("events per year:", ev.date.dt.year.value_counts().sort_index().to_dict())
    conds = [('all', ev.index == ev.index),
             ('shares < 5M', ev.so < 5e6), ('shares 5-20M', ev.so.between(5e6, 20e6)), ('shares >= 20M', ev.so >= 20e6),
             ('cap < $10M (prior close)', ev.cap < 10e6), ('cap $10-50M', ev.cap.between(10e6, 50e6)), ('cap >= $50M', ev.cap >= 50e6),
             ('price < $1', ev.prev < 1), ('price $1-5', ev.prev.between(1, 5)), ('price >= $5', ev.prev >= 5),
             ('ran +50-100%', ev.ret0 < 1), ('ran +100%+', ev.ret0 >= 1),
             ('intraday runner (gap < 10%)', ev.gap0 < .1), ('gapper (gap >= 30%)', ev.gap0 >= .3),
             ('closed top 20% of range', ev.clv >= .8), ('closed bottom 50%', ev.clv < .5),
             ('rvol 10-30x', ev.volume < 30 * ev.mvol), ('rvol 50x+', ev.volume >= 50 * ev.mvol),
             ('no news (Polygon, 2021+ only)', ~ev.news & (ev.date >= '2021')), ('news (2021+)', ev.news & (ev.date >= '2021')),
             ('reverse split prior 180d', ev.rsplit), ('-80% off 52w high', ev.dd <= -.8),
             ('day 2 of a run (prior day +30%)', ev.r_prev >= .3), ('first day', ev.r_prev < .3),
             ('listed < 2y', ev.age < 730), ('no US state (foreign)', ev.state == ''),
             ('EHGO type: <5M sh, no news, rsplit or -80%', (ev.so < 5e6) & ~ev.news & (ev.rsplit | (ev.dd <= -.8)))]
    outs = [('on', 'close -> next open (AH/overnight, long)'), ('oc2', 'next open -> next close (day 2, long)'),
            ('cc1', 'close -> next close'), ('cc5', 'close -> close +5'), ('cc20', 'close -> close +20'),
            ('oo5', 'next open -> close +5'), ('oo20', 'next open -> close +20')]
    for col, lab in outs:
        print(f"\n== {lab} (gross, long sign; short = minus)")
        for cl, m in conds:
            print(line(ev.loc[m & IS, col], cl + ' IS') + '\n' + line(ev.loc[m & ~IS, col], cl + ' OOS'))
    print("\n== dilution: shares out 40 days later vs event date")
    d = ev.dil.dropna()
    print(f"  known {len(d)}; >= +20% {(d >= .2).mean():.0%}, >= +50% {(d >= .5).mean():.0%}, median {d.median():+.1%}")
    for cl, m in conds[1:4] + conds[-1:]:
        dd = ev.loc[m, 'dil'].dropna()
        print(f"  {cl:34s} n {len(dd)} >= +20% {(dd >= .2).mean():.0%} median {dd.median():+.1%}")
    print("  close -> close +20 by later dilution (look-ahead, descriptive only):")
    print(line(ev.loc[ev.dil >= .2, 'cc20'], 'diluted >= 20%') + '\n' + line(ev.loc[ev.dil < .2, 'cc20'], 'not diluted'))
    # trades, net: 1% round trip (nano spreads), short borrow 100%/yr (hard to borrow; most have none at all)
    print("\n== net trades (1% round trip; shorts also pay 100%/yr borrow), per event")
    tr = {'long close->next open': ev.on - .01, 'long close->next close': ev.cc1 - .01,
          'short next open->close (day 2)': -ev.oc2 - .01, 'short next open->close+5': -ev.oo5 - .01 - 7 / 365,
          'short next open->close+20': -ev.oo20 - .01 - 28 / 365}
    for k, x in tr.items():
        for cl, m in (conds[0], conds[1], conds[-1]):
            print(line(x[m & IS], f"{k[:22]} {cl[:10]} IS") + '\n' + line(x[m & ~IS], f"{k[:22]} {cl[:10]} OOS"))
    print("\n== by year, short next open->close+5 net / long close->next open net (median)")
    y = ev.date.dt.year
    print(pd.DataFrame({'n': y.value_counts().sort_index(), 'short5_mean': (-ev.oo5 - .01 - 7 / 365).groupby(y).mean().round(3),
                        'short5_med': (-ev.oo5 - .01 - 7 / 365).groupby(y).median().round(3),
                        'on_mean': (ev.on - .01).groupby(y).mean().round(3), 'on_med': (ev.on - .01).groupby(y).median().round(3)}).to_string())
    big = ev.sort_values('oo5', ascending=False).head(8)[['ticker', 'ds', 'prev', 'close', 'so', 'oo5', 'oo20']]
    print("\nshort-squeeze tail (biggest next open->close+5 rises):\n" + big.to_string(index=False))
    return ev


def at(b, t):
    """Close of the last bar at or before HH:MM (nan if none that day)."""
    x = b.close[b.index.strftime('%H:%M') <= t]
    return x.iloc[-1] if len(x) else np.nan


def intra_one(tk, d0, d1):
    b0, b1 = bars(tk, d0), bars(tk, d1)
    if b0.empty or b1.empty:
        return None
    reg = b1.between_time('09:30', '15:59')
    if len(reg) < 30:
        return None
    t = reg.index.strftime('%H:%M')
    o, c = reg.open.iloc[0], reg.close.iloc[-1]
    vwap = (reg.close * reg.v).cumsum() / reg.v.cumsum()
    pre = b1.between_time('04:00', '09:29')
    r = dict(tk=tk, d0=d0, c0=at(b0.between_time('09:30', '15:59'), '15:59'), ah5=at(b0, '16:05'), ah30=at(b0, '16:30'),
             ah_end=at(b0, '19:59'), pm=at(pre, '09:29') if len(pre) else np.nan, pmh=pre.high.max() if len(pre) else np.nan,
             o=o, c=c, p10=at(reg, '10:00'))
    # short the first close under VWAP from 09:45 to 11:00, cover at the close (no stop: tails reported)
    m = (t >= '09:45') & (t < '11:00') & (reg.close < vwap).values
    r['vw_short'] = (reg.close[m].iloc[0] / c - 1) if m.any() else np.nan
    # long the first break of the premarket high before 10:30, sell at the close
    if len(pre):
        m = (t < '10:30') & (reg.high > r['pmh']).values
        r['pmh_long'] = (c / max(r['pmh'] + .01, reg.open[m].iloc[0]) - 1) if m.any() else np.nan
    return r


def intra(ev):
    ev = ev[ev.o1.notna()]
    args = list(zip(ev.ticker, ev.ds, ev.d1.dt.strftime('%Y-%m-%d')))
    print(f"intraday events {len(args)}", flush=True)
    with ThreadPoolExecutor(8) as ex:
        df = pd.DataFrame([x for x in ex.map(lambda a: intra_one(*a), args) if x])
    df = df.merge(ev[['ticker', 'ds', 'so']].rename(columns={'ticker': 'tk', 'ds': 'd0'}), on=['tk', 'd0'])
    IS = df.d0 < '2022'
    df['ah_move'] = df.ah30 / df.c0 - 1
    df['pm_gap'] = df.pm / df.c0 - 1
    tr = {'long 16:05 -> 19:59 (after hours)': df.ah_end / df.ah5 - 1,
          'long 16:05 -> next open': df.o / df.ah5 - 1,
          'short 16:05 -> next open': -(df.o / df.ah5 - 1),
          'long 16:30 -> next close if AH +10% by 16:30': (df.c / df.ah30 - 1).where(df.ah_move >= .1),
          'short 16:30 -> next close if AH +10% by 16:30': (1 - df.c / df.ah30).where(df.ah_move >= .1),
          'short 16:30 -> next close if AH <= -5%': (1 - df.c / df.ah30).where(df.ah_move <= -.05),
          'short open -> close (day 2)': 1 - df.c / df.o,
          'short 10:00 -> close if 10:00 < open': (1 - df.c / df.p10).where(df.p10 < df.o),
          'long 10:00 -> close if 10:00 > open': (df.c / df.p10 - 1).where(df.p10 > df.o),
          'short first VWAP loss 09:45-11:00 -> close': df.vw_short,
          'long open -> close if premarket gap >= +10%': (df.c / df.o - 1).where(df.pm_gap >= .1),
          'short open -> close if premarket gap >= +10%': (1 - df.c / df.o).where(df.pm_gap >= .1),
          'long premarket-high break before 10:30 -> close': df.pmh_long}
    print("AH move by 16:30 quantiles:", df.ah_move.quantile([.1, .25, .5, .75, .9]).round(3).tolist())
    print(f"corr(AH move 16:30, next open->close) {df.ah_move.corr(df.c / df.o - 1):+.2f}; "
          f"corr(premarket gap, open->close) {df.pm_gap.corr(df.c / df.o - 1):+.2f}")
    for lab, x in tr.items():
        x = x - .01   # 1% round trip
        print(f"\n== {lab}, net 1% round trip")
        for cl, m in (('all', df.index == df.index), ('shares < 5M', df.so < 5e6), ('shares >= 20M', df.so >= 20e6)):
            print(line(x[m & IS], cl + ' IS') + '\n' + line(x[m & ~IS], cl + ' OOS'))
    df.to_csv('engine/reports/low_float_runners_intra.csv', index=False)


def extra(ev):
    """Listed options on the event date (Polygon reference, as_of) and today's IBKR borrow for runners of the last 60 days."""
    from engine.experiments.auditor_scan import ibkr_borrow

    def has_opt(tk, d):
        def build():
            u = (f"https://api.polygon.io/v3/reference/options/contracts?underlying_ticker={tk}&as_of={d}&limit=1"
                 f"&apiKey={os.environ['POLYGON_API_KEY']}")
            return pd.DataFrame({'n': [len(json.loads(data._get(u)).get('results') or [])]})
        return data._cached(f"optlisted_d/{tk}/{d}", build).n.iloc[0] > 0
    e = ev[ev.date >= '2020-01-01'].copy()   # Polygon options reference history starts ~2020
    with ThreadPoolExecutor(8) as ex:
        e['opt'] = list(ex.map(lambda a: has_opt(*a), zip(e.ticker, e.ds)))
    print(f"\nlisted options on the runner day (2020+): {e.opt.mean():.0%} of {len(e)}")
    for lab, m in (('shares < 5M', e.so < 5e6), ('shares 5-20M', e.so.between(5e6, 20e6)), ('shares >= 20M', e.so >= 20e6)):
        print(f"  {lab:14s} {e.opt[m].mean():.0%} of {m.sum()}")
    e['oo5'] = e.c5 / e.o1 - 1
    IS = e.date < '2022'
    print(line(-e.oo5[e.opt & IS] - .01, 'short o->c+5 net, optionable IS') + '\n' + line(-e.oo5[e.opt & ~IS] - .01, 'short o->c+5 net, optionable OOS'))
    # FINRA consolidated daily short volume on the runner day: heavy shorting into the spike -> weaker follow-through?
    svr = []
    for d, grp in ev[ev.date >= '2018-08-01'].groupby('ds'):
        f = data.ROOT / 'finra' / f"CNMSshvol{d.replace('-', '')}.txt"
        if f.exists():
            s = pd.read_csv(f, sep='|', usecols=['Symbol', 'ShortVolume', 'TotalVolume'])
            svr.append(grp[['ticker', 'ds']].merge(s, left_on='ticker', right_on='Symbol'))
    s = pd.concat(svr).merge(ev[['ticker', 'ds', 'o1', 'c1', 'c5', 'date']], on=['ticker', 'ds'])
    s['svr'] = s.ShortVolume / s.TotalVolume
    s['oo5'] = s.c5 / s.o1 - 1
    q = s.svr.quantile([1 / 3, 2 / 3]).tolist()
    print(f"\nFINRA short-volume ratio on the runner day: n {len(s)}, terciles {[round(x, 2) for x in q]}")
    for lab, m in (('svr low', s.svr < q[0]), ('svr mid', s.svr.between(*q)), ('svr high', s.svr > q[1])):
        print(line(-s.oo5[m & (s.date < '2022')] - .01, f'short o->c+5 net {lab} IS') + '\n' + line(-s.oo5[m & (s.date >= '2022')] - .01, f'short o->c+5 net {lab} OOS'))
    rec = ev[ev.date >= ev.date.max() - pd.Timedelta(days=60)][['ticker', 'ds', 'so', 'close']]
    b = rec.merge(ibkr_borrow(), on='ticker', how='left')
    print(f"\nIBKR borrow today for {len(b)} runners of the last 60 days: listed {b.fee.notna().mean():.0%}, "
          f"shares available > 0 {(b.available > 0).mean():.0%}, fee median {b.fee.median():.0f}%/yr, fee > 50% {(b.fee > 50).mean():.0%}")
    print(b.sort_values('ds', ascending=False).head(25).to_string(index=False))


def book(ev):
    """Short book: short at the next open, buy-stop at +S% over entry on daily highs (fill at the worse of the stop and
    that day's open), else cover at close +20 (delisted: last close). Fixed W of starting equity per name, P&L summed
    by entry month (no compounding). Borrow fee scenarios in %/yr on the held days; 1% round trip."""
    p = panel()[['ticker', 'date', 'open', 'high', 'close']]
    sel = ev[ev.o1.notna() & (ev.so < 5e6)].copy()
    sel['ehgo'] = ~sel.news & (sel.rsplit | (sel.prev / sel.hi252 - 1 <= -.8))
    p = p[p.ticker.isin(set(sel.ticker))]
    gp = dict(tuple(p.groupby('ticker')))
    rows = []
    for e in sel.itertuples():
        x = gp[e.ticker]
        x = x[x.date > e.date].head(21)          # day 1 (entry) .. day 21 (= close +20)
        if x.empty or (x.date.iloc[-1] - e.date).days > 40:
            continue
        ent = x.open.iloc[0]
        r = dict(ticker=e.ticker, date=e.date, ehgo=e.ehgo, days=len(x), base=1 - x.close.iloc[-1] / ent)
        for s in (.5, 1, 2):
            stop = ent * (1 + s)
            hit = np.flatnonzero(x.high.values >= stop)
            if len(hit):
                k = hit[0]
                r[f'stop{s:g}'], r[f'days{s:g}'] = 1 - max(stop, x.open.values[k]) / ent, k + 1
            else:
                r[f'stop{s:g}'], r[f'days{s:g}'] = r['base'], len(x)
        rows.append(r)
    b = pd.DataFrame(rows)
    b['days_base'] = b.days
    print(f"\nshort book events (shares < 5M) {len(b)}, EHGO type {b.ehgo.sum()}")
    for grp, m in (('shares < 5M', b.index == b.index), ('EHGO type', b.ehgo)):
        for col, dcol in (('base', 'days_base'), ('stop0.5', 'days0.5'), ('stop1', 'days1'), ('stop2', 'days2')):
            for fee in (1, 3, 6):
                r = b.loc[m, col] - .01 - fee * b.loc[m, dcol] * 1.4 / 365      # sessions -> calendar days
                IS = b.loc[m, 'date'] < '2022'
                mo = (r * .02).groupby(b.loc[m, 'date'].dt.to_period('M')).sum()   # 2% of equity per name
                eq = mo.cumsum()
                print(line(r[IS], f"{grp} {col} fee {fee * 100}% IS") + '\n' + line(r[~IS], f"{grp} {col} fee {fee * 100}% OOS")
                      + f"\n    2%/name book: {mo.sum() / ((b.date.max() - b.date.min()).days / 365):+.1%}/yr, monthly Sharpe {mo.mean() / mo.std() * np.sqrt(12):.2f}, "
                      f"max DD {(eq - eq.cummax()).min():+.1%}, worst month {mo.min():+.1%}, years +: "
                      f"{(mo.groupby(mo.index.year).sum() > 0).sum()}/{mo.index.year.nunique()}")
    w = b.sort_values('base').head(5)[['ticker', 'date', 'base', 'stop1']]
    print("\nworst 5 unstopped shorts:\n" + w.to_string(index=False))
    b.to_csv('engine/reports/low_float_runners_book.csv', index=False)


if __name__ == '__main__':
    stage = sys.argv[1] if len(sys.argv) > 1 else 'daily'
    ev = pd.read_parquet(OUT) if OUT.exists() and stage != 'rebuild' else build_events()
    if stage in ('daily', 'rebuild'):
        daily(ev)
    elif stage == 'intra':
        intra(ev)
    elif stage == 'extra':
        extra(ev)
    elif stage == 'book':
        book(ev)
