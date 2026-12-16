"""Standalone event trades, QQQ 1999+ (yfinance daily) with era splits and a random-day placebo:
(A) mega-cap earnings window (one of AAPL/MSFT/NVDA/AMZN/META/GOOGL reports within 10 calendar days, the live skip mask):
    QQQ daily return in vs out of the window; short QQQ in the window; B&H only outside the window. 2020+ options: buy a
    7-day 0.30-delta put (or 0.40/0.20 bear put spread) at each window start, hold to expiry (ask in, intrinsic out).
(B) FOMC rate decision day (EODHD calendar, as far back as it goes): long QQQ close t-1 to close t; 2020+ options: buy a
    7-day 0.50-delta call at t-1 close, sell at the t close bid."""
import json, os, urllib.parse
import numpy as np
import pandas as pd
import yfinance as yf
from engine import data
from engine.backtest import pick
from engine.experiments.wheel import earnings_block, stats
from engine.experiments.wheel_gated_put_check import quote, t, bt

q = yf.download('QQQ', start='1999-03-10', auto_adjust=True, progress=False)['Close'].squeeze()
q.index = pd.DatetimeIndex(q.index).tz_localize(None).normalize()
r = q.pct_change().dropna()
ERAS = (('1999-2008', '1999', '2008'), ('2009-2019', '2009', '2019'), ('2020+', '2020', '2030'))
rng = np.random.default_rng(0)


def report(name, on):
    """Daily QQQ return on `on` days vs the rest, per era, t, and a placebo: share of 1000 random same-size day sets with a higher mean."""
    on = on.reindex(r.index).fillna(False)
    a, z = r[on], r[~on]
    tt = (a.mean() - z.mean()) / np.sqrt(a.var() / len(a) + z.var() / len(z))
    pl = np.mean([r.iloc[rng.choice(len(r), len(a), replace=False)].mean() >= a.mean() for _ in range(1000)])
    print(f"{name}: {on.mean():.0%} of days, mean {a.mean():+.3%} vs {z.mean():+.3%}/day, t {tt:+.2f}, placebo P(random >= on) {pl:.3f}", flush=True)
    for era, s, e in ERAS:
        o, x = on[s:e], r[s:e]
        print(f"   {era}: on {x[o].mean():+.3%} (n {o.sum()}) vs off {x[~o].mean():+.3%}", flush=True)
    for nm, v in (('B&H', r), ('only on', r.where(on, 0)), ('only off', r.where(~on, 0)), ('short on, long off', r.where(~on, -r))):
        print(f"   {nm:20s} " + " | ".join(f"{era} {stats((1 + v[s0:e0]).cumprod())['cagr'] * 100:6.2f}/{stats((1 + v[s0:e0]).cumprod())['sharpe']:.2f}" for era, s0, e0 in ERAS), flush=True)


# (A) earnings window
win = pd.Series(earnings_block(r.index), r.index)
report('(A) mega-cap earnings window', win)
starts = win[win & ~win.shift(1, fill_value=False)].index
sess = pd.DatetimeIndex(bt.sessions)
S = t.close
rows = []
for d in starts[starts >= sess[0]]:
    if d not in sess:
        continue
    sp = S[d]
    sf = t.surface(d, 'P', bt.rate.get(d, 0))
    for nm, legs in (('put 0.30', ((0.30, 1),)), ('bear put 0.40/0.20', ((0.40, 1), (0.20, -1)))):
        o = [pick(sf, dl, 7, (dl - 0.1, dl + 0.1), bt.cfg.costs) for dl, _ in legs]
        if any(x is None for x in o) or len({x.expiration for x in o}) > 1 or pd.Timestamp(o[0].expiration) > sess[-1]:
            continue
        x = pd.Timestamp(o[0].expiration)
        cost = sum(n * (row.ask if n > 0 else row.bid) for row, (_, n) in zip(o, legs))
        pay = sum(n * max(row.strike - S[x], 0) for row, (_, n) in zip(o, legs))
        rows.append(dict(trade=nm, d=d, ret=(pay - cost) / cost, qqq=S[x] / sp - 1))
P = pd.DataFrame(rows)
for nm, z in P.groupby('trade'):
    print(f"   {nm}: n {len(z)}, mean {z.ret.mean():+.1%} of premium (t {z.ret.mean() / z.ret.std() * np.sqrt(len(z)):+.2f}), win {(z.ret > 0).mean():.0%}, "
          f"median {z.ret.median():+.1%}, QQQ to expiry {z.qqq.mean():+.2%}; by year " +
          ", ".join(f"{y} {v:+.0%}" for y, v in z.groupby(z.d.dt.year).ret.mean().items()), flush=True)


# (B) FOMC day
def build():
    out = []
    for m in pd.date_range('1999-01-01', '2027-01-01', freq='MS')[:-1]:
        u = urllib.parse.urlencode({'api_token': os.environ['EODHD_API_KEY'], 'fmt': 'json', 'country': 'US', 'limit': 1000,
                                    'from': f'{m:%Y-%m-%d}', 'to': f'{m + pd.offsets.MonthEnd():%Y-%m-%d}'})
        out += [e['date'][:10] for e in json.loads(data._get('https://eodhd.com/api/economic-events?' + u)) if e['type'] == 'Fed Interest Rate Decision']
    return pd.DataFrame({'date': sorted(set(out))})


fomc = pd.DatetimeIndex(pd.to_datetime(data._cached('fomc_1999', build).date)).normalize()
print(f"(B) FOMC: {len(fomc)} decisions, first {fomc.min():%Y-%m-%d}", flush=True)
report('(B) FOMC decision day', pd.Series(r.index.isin(fomc), r.index))
report('(B) day before FOMC', pd.Series(r.index.isin(r.index[np.flatnonzero(r.index.isin(fomc)) - 1]), r.index))
rows = []
for d in fomc[(fomc > sess[0]) & (fomc <= sess[-1])]:
    if d not in sess:
        continue
    p = sess[sess.get_loc(d) - 1]
    row = pick(t.surface(p, 'C', bt.rate.get(p, 0)), 0.50, 7, (0.40, 0.60), bt.cfg.costs)
    if row is None:
        continue
    out = quote(d, 'C', row.strike, row.expiration, lambda z: z.bid)
    if np.isnan(out):
        continue
    rows.append(dict(d=d, ret=out / row.ask - 1, qqq=S[d] / S[p] - 1))
C = pd.DataFrame(rows)
print(f"   0.50-delta call t-1 close to t close: n {len(C)}, mean {C.ret.mean():+.1%} (t {C.ret.mean() / C.ret.std() * np.sqrt(len(C)):+.2f}), "
      f"win {(C.ret > 0).mean():.0%}, QQQ {C.qqq.mean():+.2%}; 2020-22 {C[C.d < '2023'].ret.mean():+.1%}, 2023+ {C[C.d >= '2023'].ret.mean():+.1%}", flush=True)
