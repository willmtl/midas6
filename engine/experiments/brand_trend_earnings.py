"""Brand search spikes -> next earnings and the stock 5-60 trading days later.
Events: a branded query in a Google Trends weekly 'rising' list (sentiment DB: google_trends WeekQuery x QueryBrand x
BrandTicker owner as of the spike week, any category). Entry = close of the first session after the spike week (the week is known by Sunday).
Per ticker, a spike within 90 days of the last kept one is the same event. Returns are split-adjusted, minus SPY.
Earnings: the first report after the spike week: beat = EPS above estimate, yoy = EPS above the same quarter a year
earlier. Baselines: every report of the same tickers; every Monday entry of the same tickers.
Caveats: owner history from Claude Opus, not verified line by line; EODHD estimates not point-in-time.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/brand_trend_earnings.py"""
import numpy as np
import pandas as pd
import psycopg2

from engine import data

H = [5, 10, 20, 40, 60]
START = '2004-01-01'

with psycopg2.connect('postgres://rotation:rotation@db:5432/sentiment') as c:
    ev = pd.read_sql("""select o->>'ticker' as ticker, o->>'company' as company, w.week, w.query, w.value as growth,
        w.category, q.brand from google_trends_weekquery w join google_trends_querybrand q on q.query = w.query
        join google_trends_brandticker t on t.brand = q.brand
        cross join lateral (select o from jsonb_array_elements(t.owners) o where (o->>'from')::date <= w.week
                            order by (o->>'from')::date desc limit 1) x
        where w.list = 'rising' order by w.week""", c)   # owner as of the spike week
ev = ev[ev['ticker'] != '']
ev['week'] = pd.to_datetime(ev['week'])

spy = data.bars('SPY', start=START)['adj_close']


def broken(px, a, z):
    """Days a..z hold a trading pause over 30 days (often a reused symbol: BBBY, Bed Bath to 2023, Beyond from 2025)
    or a one-day move over 5x either way (bad print or symbol switch: SSNLF 2000x, BBI 9.6x; AMC's real 4x day passes).
    A zero or missing close counts as a bad print."""
    w = px.iloc[max(a, 0):min(z, len(px) - 1) + 1]
    r = w / w.shift()
    return w.index.to_series().diff().max() > pd.Timedelta(days=30) or ((r > 5) | (r < .2)).any() or not (w > 0).all()


def fwd(px, i, dead=False):   # dead: delisted before the data end, exit at the last close (SPY frozen there too)
    return [px.iloc[min(i + h, len(px) - 1)] / px.iloc[i] - 1 if i + h < len(px) or dead else np.nan for h in H]


def path(b, px, i):
    """60d hold from close i: best high (hindsight) and +10/20/30% targets hit before a -20% low (tradable)."""
    if i + 60 >= len(px):
        return {'max60': np.nan, '+10%': np.nan, '+20%': np.nan, '+30%': np.nan}
    hi = b['adj_high'].values[i + 1:i + 61] / px.iloc[i] - 1
    stop = np.flatnonzero(b['adj_low'].values[i + 1:i + 61] / px.iloc[i] - 1 <= -.2)
    return {'max60': hi.max(), **{f'+{g:.0%}': float((hi[:stop[0] if len(stop) else 60] >= g).any()) for g in (.1, .2, .3)}}


rows, base_ret, base_earn = [], [], []
for tk, g in ev.groupby('ticker'):
    try:
        b = data.bars(tk, start=START)
        b = b.assign(**{k: pd.to_numeric(b[k]) for k in ('adj_close', 'adj_high', 'adj_low')})   # some sources hold None: object dtype
        px = b['adj_close']
        er = data.earnings(tk).dropna(subset=['report_date', 'eps_actual'])
    except Exception as e:
        print(f'skip {tk}: {e}')
        continue
    if px.empty:
        continue
    s = spy.reindex(px.index).ffill()
    dead = px.index[-1] < spy.index[-1] - pd.Timedelta(days=10)
    er = er.assign(report_date=pd.to_datetime(er['report_date']).astype('datetime64[ns]'),   # same unit as date - 365 days, for merge_asof
                   eps_estimate=er['eps_estimate'].astype(float)).sort_values('report_date').reset_index(drop=True)
    # same quarter last year by date, not 4 rows back: EODHD skips quarters
    ago = pd.merge_asof(er[['report_date']].assign(t=er['report_date'] - pd.Timedelta(days=365)),
                        er[['report_date', 'eps_actual']].rename(columns={'report_date': 't', 'eps_actual': 'ago'}),
                        on='t', direction='nearest', tolerance=pd.Timedelta(days=45))['ago']
    er['yoy'] = (er['eps_actual'] > ago).where(ago.notna())
    er['beat'] = (er['eps_actual'] > er['eps_estimate']).where(er['eps_estimate'].notna())
    base_earn.append(er[er['report_date'] >= g['week'].min()])
    for i in np.flatnonzero(px.index.dayofweek == 0)[::4]:   # every 4th Monday: baseline entries
        if broken(px, i, i + 60):
            continue
        base_ret.append({**path(b, px, i), **{f'ex{h}': r for h, r in zip(H, np.subtract(fwd(px, i, dead), fwd(s, i, dead)))}})
    last = None
    for _, e in g.sort_values('week').iterrows():
        if last is not None and e['week'] - last < pd.Timedelta(days=90):
            continue
        last = e['week']
        i = px.index.searchsorted(e['week'] + pd.Timedelta(days=7))
        if i >= len(px) or px.index[i] > e['week'] + pd.Timedelta(days=14) or broken(px, i, i + 60):   # no prices yet at the spike (listed later)
            continue
        nxt = er[er['report_date'] > px.index[i]]   # reports up to entry day are priced in.head(1)
        rows.append({**e[['ticker', 'brand', 'query', 'growth', 'category']], 'week': e['week'].date(),
                     'beat': nxt['beat'].iloc[0] if len(nxt) else np.nan,
                     'yoy': nxt['yoy'].iloc[0] if len(nxt) else np.nan,
                     **path(b, px, i),
                     **{f'ex{h}': r for h, r in zip(H, np.subtract(fwd(px, i, dead), fwd(s, i, dead)))}})

R = pd.DataFrame(rows)
B = pd.DataFrame(base_ret)
E = pd.concat(base_earn)
pd.set_option('display.width', 250, 'display.max_rows', 500, 'display.max_colwidth', 32)


def summary(name, d):
    out = f'{name:<22} n={len(d):4d}  beat {d["beat"].mean()*100:5.1f}%  yoy {d["yoy"].mean()*100:5.1f}%'
    for h in H:
        x = d[f'ex{h}'].dropna()
        t = x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 2 else np.nan
        out += f' | {h}d {x.mean()*100:+5.1f}% med {x.median()*100:+5.1f} win {(x > 0).mean()*100:3.0f}% t {t:4.1f}'
    if 'max60' in d:
        out += f' | best high 60d med {d["max60"].median()*100:+5.1f}%, hit before -20%: ' + ' '.join(
            f'{k} {d[k].mean()*100:3.0f}%' for k in ('+10%', '+20%', '+30%'))
    print(out)


print(f'{len(R)} spike events, {R["ticker"].nunique()} tickers, {R["week"].min()} .. {R["week"].max()}')
print('excess return vs SPY after entry (mean, median, % above SPY, t-stat); best high = raw, hindsight; targets = raw, tradable:')
summary('baseline (same names)', B.assign(beat=E['beat'].mean(), yoy=E['yoy'].mean()))
summary('all spikes', R)
summary('breakout (>=2500%)', R[R['growth'] >= 2500])
summary('growth < 2500%', R[R['growth'] < 2500])
summary('all-searches list', R[R['category'] == 0])
summary('category lists only', R[R['category'] != 0])
print()
print(R.drop(columns='category').assign(**{f'ex{h}': (R[f'ex{h}'] * 100).round(1) for h in H}, max60=(R['max60'] * 100).round(1)).to_string(index=False))
