"""Lean harness for the ideas25 tests (engine/reports/new_ideas_2026-12-24.md): QQQ 15:50 chains with BS IV/delta,
weekly short put, weekly double calendar, monthly put spread, verdict stats (IS 2020-23 / OOS 2024+, tails, top-k drop).
shortcut: standalone legs, not the full live stack; a candidate that survives here still needs the stack run.
Fills: sells at mid - 0.25 x half-spread... no: mid -/+ 0.25 x (ask - bid), $0.65 a contract, like _stack_iter_helpers' phi."""
import glob, os
import numpy as np
import pandas as pd
from engine import data

C = 'engine/.cache'
SLIP, FEE = 0.25, 0.65
IS_END = pd.Timestamp('2023-12-31')


def _ncdf(x):
    return 0.5 * (1 + np.vectorize(__import__('math').erf)(x / np.sqrt(2))) if np.ndim(x) else 0.5 * (1 + __import__('math').erf(x / 2 ** .5))


try:
    from math import erf as _erf
    _verf = np.frompyfunc(_erf, 1, 1)
except Exception:
    pass


def ncdf(x):
    x = np.asarray(x, float)
    # Abramowitz-Stegun 7.1.26 via erf approx (|err| < 1.5e-7), vectorized
    z = np.abs(x) / np.sqrt(2)
    t = 1 / (1 + 0.3275911 * z)
    y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-z * z)
    return 0.5 * (1 + np.sign(x) * y)


def bs(S, K, T, sig, call, r):
    sq = sig * np.sqrt(T)
    d1 = (np.log(S / K) + (r + sig * sig / 2) * T) / sq
    d2 = d1 - sq
    c = S * ncdf(d1) - K * np.exp(-r * T) * ncdf(d2)
    p = c - S + K * np.exp(-r * T)
    return np.where(call, c, p), np.where(call, ncdf(d1), ncdf(d1) - 1)


def iv(price, S, K, T, call, r):
    lo, hi = np.full(len(price), 0.01), np.full(len(price), 3.0)
    for _ in range(50):
        m = (lo + hi) / 2
        p, _ = bs(S, K, T, m, call, r)
        up = p > price
        hi, lo = np.where(up, m, hi), np.where(up, lo, m)
    return (lo + hi) / 2


def close():
    b = data.bars('QQQ', '2013-01-01')
    return b.close, b.adj_close


def rate():
    f = sorted(glob.glob(f'{C}/fred/DTB3*'))
    x = pd.read_csv(f[0], index_col=0, parse_dates=True).iloc[:, 0] if f[0].endswith('csv') else pd.read_parquet(f[0]).iloc[:, 0]
    return pd.to_numeric(x, errors='coerce').ffill() / 100


def surface(tk='QQQ'):
    """All 15:50 quotes 1-70 DTE, 0.7-1.2 moneyness, with parity spot, IV, delta. Cached to engine/.cache/ideas25_surf_QQQ.parquet."""
    p = f'{C}/ideas25_surf_{tk}.parquet'
    if os.path.exists(p):
        return pd.read_parquet(p)
    fs = sorted(glob.glob(f'{C}/chain_1550/{tk}/20[12][0-5].parquet')) + [max(glob.glob(f'{C}/chain_1550/{tk}/2026_*.parquet'))]
    r = rate()
    out = []
    for f in fs:
        g = pd.read_parquet(f)
        g = g[(g.bid > 0) & (g.ask >= g.bid)].copy()
        g['dte'] = (g.expiration - g.date).dt.days
        g = g[(g.dte >= 1) & (g.dte <= 70)]
        g['mid'] = (g.bid + g.ask) / 2
        # parity spot from the nearest expiry, strikes where |C - P| is smallest
        w = g.pivot_table(index=['date', 'expiration', 'strike'], columns='right', values='mid').dropna().reset_index()
        w['d'] = (w['C'] - w['P']).abs()
        w = w[w.expiration == w.groupby('date').expiration.transform('min')]
        sp = w.sort_values('d').groupby('date').head(3).assign(s=lambda x: x.strike + x['C'] - x['P']).groupby('date').s.median()
        g['S'] = g.date.map(sp)
        g = g.dropna(subset=['S'])
        g = g[(g.strike / g.S > 0.7) & (g.strike / g.S < 1.2)]
        g['r'] = g.date.map(r.reindex(pd.DatetimeIndex(sorted(g.date.unique())), method='ffill')).fillna(0.02)
        T = (g.dte.values + 0.25) / 365
        call = (g.right == 'C').values
        g['iv'] = iv(g.mid.values, g.S.values, g.strike.values, T, call, g.r.values)
        g['delta'] = bs(g.S.values, g.strike.values, T, g.iv.values, call, g.r.values)[1]
        out.append(g)
        print('surface', f, len(g), flush=True)
    s = pd.concat(out, ignore_index=True)
    s = s[(s.iv > 0.02) & (s.iv < 2.9)]
    s.to_parquet(p)
    return s


def by_day(s):
    return {d: g for d, g in s.groupby('date')}


def sell_px(q):
    return q.mid - SLIP * (q.ask - q.bid)


def buy_px(q):
    return q.mid + SLIP * (q.ask - q.bid)


def nearest_exp(g, dte):
    e = g.groupby('expiration').dte.first()
    return e.index[(e - dte).abs().argmin()] if len(e) else None


def pick(g, right, exp, delta=None, strike=None):
    x = g[(g.right == right) & (g.expiration == exp)]
    if x.empty:
        return None
    i = (x.delta.abs() - abs(delta)).abs().values.argmin() if strike is None else (x.strike - strike).abs().values.argmin()
    return x.iloc[i]


def quote(g, right, exp, k):
    x = g[(g.right == right) & (g.expiration == exp) & (g.strike == k)]
    return None if x.empty else x.iloc[0]


def settle(px, right, k, d):
    s = px.get(d, np.nan)
    if np.isnan(s):
        s = px[:d].iloc[-1]
    return max(k - s, 0) if right == 'P' else max(s - k, 0)


def fridays(days):
    d = pd.Series(days, days)
    wk = d.groupby(d.dt.to_period('W-FRI')).max()
    return list(wk.values)


def weekly_puts(D, px, entries, delta=0.20, dte=7, strike_fn=None, size=None):
    """Short put each entry day, held to expiry (cash settle on the unadjusted close). Return per trade on strike notional."""
    rows = []
    for d in entries:
        g = D.get(d)
        if g is None:
            continue
        exp = nearest_exp(g[g.right == 'P'], dte)
        if exp is None or abs((exp - d).days - dte) > 3:
            continue
        q = pick(g, 'P', exp, delta=delta, strike=None if strike_fn is None else strike_fn(d, g, exp))
        if q is None:
            continue
        cr = sell_px(q) - FEE / 100
        pay = settle(px, 'P', q.strike, exp)
        rows.append(dict(date=d, exp=exp, k=q.strike, S=q.S, delta=q.delta, iv=q.iv, credit=cr, pay=pay,
                         ret=(cr - pay) / q.strike * (1 if size is None else size(d))))
    return pd.DataFrame(rows).set_index('date')


def stats(r, ppy=52, label=''):
    """r: per-period returns (Series indexed by date). CAGR/Sharpe/maxDD all, IS, OOS; worst 5; drop-top-5 Sharpe."""
    def one(x):
        if len(x) < 5 or x.std() == 0:
            return 'n/a'
        eq = (1 + x).cumprod()
        yrs = len(x) / ppy
        cagr = eq.iloc[-1] ** (1 / yrs) - 1
        dd = (eq / eq.cummax() - 1).min()
        return f'{cagr * 100:6.2f}/{x.mean() / x.std() * ppy ** .5:5.2f}/{dd * 100:6.2f}'
    r = r.dropna()
    top = r.drop(r.nlargest(5).index)
    return (f'{label:34s} all {one(r)} | IS {one(r[r.index <= IS_END])} | OOS {one(r[r.index > IS_END])} | n {len(r)}'
            f' | worst5 {r.nsmallest(5).sum() * 100:6.2f}% | best5 {r.nlargest(5).sum() * 100:5.2f}% | Shp-top5 {top.mean() / top.std() * ppy ** .5:5.2f}')


def report(name, lines):
    os.makedirs('engine/reports', exist_ok=True)
    open(f'engine/reports/ideas25_{name}.txt', 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))
