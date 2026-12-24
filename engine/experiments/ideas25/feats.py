"""Daily features known at the 15:50 entry for the ideas25 gates (ideas 5-8, 11, 12, 16, 17, 25), plus the weekly double calendar
engine. Cached to engine/.cache/ideas25_feats.parquet. Features use closes up to the previous session plus today's 15:50 chain."""
import os
import sys
sys.path.insert(0, 'engine/experiments/ideas25')
from _h import *

SECT = ['XLK', 'XLF', 'XLE', 'XLV', 'XLI', 'XLY', 'XLP', 'XLU', 'XLB']


def mfiv(g, exp, d):
    """Model-free (VIX-style) implied variance for one expiry from the OTM strip."""
    x = g[g.expiration == exp]
    if x.empty:
        return np.nan
    S, r = x.S.iloc[0], x.r.iloc[0]
    T = max((exp - d).days, 1) / 365
    F = S * np.exp(r * T)
    p = x[(x.right == 'P') & (x.strike <= F)].sort_values('strike')
    c = x[(x.right == 'C') & (x.strike > F)].sort_values('strike')
    q = pd.concat([p, c])
    if len(p) < 3 or len(c) < 3:
        return np.nan
    K = q.strike.values
    dK = np.gradient(K)
    K0 = p.strike.iloc[-1]
    return 2 / T * np.sum(dK / K ** 2 * np.exp(r * T) * q.mid.values) - (F / K0 - 1) ** 2 / T


def garch_fit(r):
    """GARCH(1,1) Gaussian MLE by grid search, variance targeting (numpy only)."""
    v = r.var()
    best = (-np.inf, None)
    for a in np.arange(0.02, 0.26, 0.02):
        for b in np.arange(0.60, 0.99, 0.01):
            if a + b >= 0.995:
                continue
            w = v * (1 - a - b)
            h = np.empty(len(r)); h[0] = v
            for i in range(1, len(r)):
                h[i] = w + a * r[i - 1] ** 2 + b * h[i - 1]
            ll = -0.5 * np.sum(np.log(h) + r ** 2 / h)
            if ll > best[0]:
                best = (ll, (w, a, b))
    return best[1]


def hmm2(x, iters=60):
    """2-state Gaussian HMM, Baum-Welch (scaled). Returns params (pi, A, mu, sd)."""
    mu = np.array([x.mean(), x.mean()]); sd = np.array([x.std() * 0.6, x.std() * 1.8])
    A = np.array([[0.98, 0.02], [0.05, 0.95]]); pi = np.array([0.5, 0.5])
    n = len(x)
    for _ in range(iters):
        B = np.exp(-0.5 * ((x[:, None] - mu) / sd) ** 2) / sd + 1e-300
        al = np.empty((n, 2)); c = np.empty(n)
        al[0] = pi * B[0]; c[0] = al[0].sum(); al[0] /= c[0]
        for t in range(1, n):
            al[t] = (al[t - 1] @ A) * B[t]; c[t] = al[t].sum(); al[t] /= c[t]
        be = np.ones((n, 2))
        for t in range(n - 2, -1, -1):
            be[t] = (A @ (B[t + 1] * be[t + 1])) / c[t + 1]
        gm = al * be; gm /= gm.sum(1, keepdims=True)
        xi = (al[:-1, :, None] * A[None] * (B[1:] * be[1:])[:, None, :]) / c[1:, None, None]
        A = xi.sum(0) / xi.sum(0).sum(1, keepdims=True)
        pi = gm[0]
        mu = (gm * x[:, None]).sum(0) / gm.sum(0)
        sd = np.sqrt((gm * (x[:, None] - mu) ** 2).sum(0) / gm.sum(0)) + 1e-6
    o = np.argsort(sd)
    return pi[o], A[np.ix_(o, o)], mu[o], sd[o]


def hmm_filter(x, p):
    pi, A, mu, sd = p
    B = np.exp(-0.5 * ((x[:, None] - mu) / sd) ** 2) / sd + 1e-300
    a = pi * B[0]; a /= a.sum(); out = [a[1]]
    for t in range(1, len(x)):
        a = (a @ A) * B[t]; a /= a.sum(); out.append(a[1])
    return np.array(out)


def build(D, days):
    px, adj = close()
    lr = np.log(adj).diff().dropna()
    f = pd.DataFrame(index=pd.DatetimeIndex(days))
    prev = lambda s: s.shift(1).reindex(f.index, method='ffill')   # value known at the prior close
    # realized vol, semivariance (20 sessions to the prior close)
    f['rv20'] = prev(lr.rolling(20).std() * np.sqrt(252))
    f['semi'] = prev(lr.clip(upper=0).pow(2).rolling(20).sum() / lr.clip(lower=0).pow(2).rolling(20).sum())
    # option features from today's 15:50 chain
    rows = []
    for d in f.index:
        g = D.get(d)
        if g is None:
            rows.append({}); continue
        P = g[g.right == 'P']
        e7, e30 = nearest_exp(P, 7), nearest_exp(P, 30)
        o = {}
        if e7 is not None:
            o['iv7'] = np.sqrt(max(mfiv(g, e7, d), 0)) if (e7 - d).days >= 2 else np.nan
            q = pick(g, 'P', e7, delta=0.20); o['ivp20'] = q.iv if q is not None else np.nan
        if e30 is not None:
            a = pick(g, 'P', e30, delta=0.50); b = pick(g, 'P', e30, delta=0.25)
            if a is not None and b is not None:
                o['atm30'], o['skew'] = a.iv, b.iv - a.iv
        rows.append(o)
    f = f.join(pd.DataFrame(rows, index=f.index))
    f['vrp'] = f.iv7 ** 2 - f.rv20 ** 2
    f['dskew'] = f['skew'].diff()
    f['volvol'] = f.atm30.diff().rolling(20).std()
    # GARCH(1,1): refit each January on returns since 2013 up to the prior year-end; 5-day mean variance forecast
    g5 = pd.Series(np.nan, f.index)
    r = lr.values * 100
    for y in sorted(set(f.index.year)):
        tr = lr[lr.index < f'{y}-01-01'].values * 100
        w, a, b = garch_fit(tr[-2500:])
        h = np.empty(len(r)); h[0] = r.var()
        for i in range(1, len(r)):
            h[i] = w + a * r[i - 1] ** 2 + b * h[i - 1]
        hn = pd.Series(w + a * r ** 2 + b * h, lr.index)          # forecast for the next day, known at the close
        idx = f.index[f.index.year == y]
        h1 = prev(hn).reindex(idx)
        lv = w / (1 - a - b)
        fc = [lv + (h1 - lv) * (a + b) ** k for k in range(5)]
        g5[idx] = np.sqrt(sum(fc) / 5 * 252) / 100
    f['garch'] = g5
    f['iv_garch'] = f.ivp20 / f.garch
    # 2-state HMM on daily returns, refit each January, filtered (no smoothing) high-vol probability at the prior close
    hm = pd.Series(np.nan, f.index)
    for y in sorted(set(f.index.year)):
        tr = lr[lr.index < f'{y}-01-01'].values * 100
        p = hmm2(tr[-2000:])
        allr = lr[lr.index < f'{y + 1}-01-01']
        pr = pd.Series(hmm_filter(allr.values * 100, p), allr.index)
        idx = f.index[f.index.year == y]
        hm[idx] = prev(pr).reindex(idx)
    f['hmm_hi'] = hm
    # CUSUM on standardized log squared returns (1y window): alarm in the last 10 sessions
    z = np.log(lr ** 2 + 1e-10)
    z = (z - z.rolling(252).mean()) / z.rolling(252).std()
    s, al = 0.0, []
    for v in z.fillna(0).values:
        s = max(0.0, s + v - 0.5)
        al.append(s > 5)
        if s > 5:
            s = 0.0
    f['cusum'] = prev(pd.Series(al, lr.index).astype(float).rolling(10).max())
    # turbulence and absorption ratio on sector SPDRs
    R = pd.concat({t: np.log(data.bars(t, '2013-01-01').adj_close).diff() for t in SECT}, axis=1).dropna()
    tu, ar = {}, {}
    for i in range(252, len(R)):
        w = R.iloc[i - 252:i]
        x = R.iloc[i].values - w.mean().values
        cv = w.cov().values
        tu[R.index[i]] = float(x @ np.linalg.pinv(cv) @ x)
        ev = np.linalg.eigvalsh(cv)
        ar[R.index[i]] = ev[-1] / ev.sum()
    tu, ar = pd.Series(tu), pd.Series(ar)
    f['turb'] = prev(tu.rolling(5).mean())
    f['turb_pct'] = prev(tu.rolling(5).mean().rolling(252).rank(pct=True))
    f['ar_shift'] = prev((ar.rolling(15).mean() - ar.rolling(252).mean()) / ar.rolling(252).std())
    # EWMA vol for the conformal band (idea 25)
    f['ewma'] = prev(np.sqrt((lr ** 2).ewm(alpha=0.06).mean() * 252))
    return f


def calendar(D, px, entries, delta=0.15, dte_s=7, dte_l=30, strike_shift=0.0):
    """Weekly double calendar: short put and call at |delta| on the ~7 DTE expiry, long the same strikes on ~30 DTE.
    Exit at the short expiry's 15:50: shorts settle on the close, longs sold at sell_px. P&L per share / S."""
    rows = []
    for d in entries:
        g = D.get(d)
        if g is None:
            continue
        es, el = nearest_exp(g, dte_s), nearest_exp(g, dte_l)
        if es is None or el is None or abs((es - d).days - dte_s) > 3 or el <= es:
            continue
        legs, cost = [], 0.0
        for rt in ('P', 'C'):
            q = pick(g, rt, es, delta=delta if rt == 'C' else -delta)
            if q is None:
                break
            k = q.strike * (1 + strike_shift)
            qs, ql = quote(g, rt, es, k), quote(g, rt, el, k)
            if qs is None or ql is None:
                break
            cost += buy_px(ql) - sell_px(qs) + 3 * FEE / 100
            legs.append((rt, k))
        if len(legs) < 2:
            continue
        gx = D.get(es)
        if gx is None:
            continue
        val = 0.0
        for rt, k in legs:
            ql = quote(gx, rt, el, k)
            if ql is None:
                val = np.nan; break
            val += sell_px(ql) - settle(px, rt, k, es)
        S = g.S.iloc[0]
        rows.append(dict(date=d, exp=es, debit=cost, pnl=val - cost, ret=(val - cost) / S))
    return pd.DataFrame(rows).set_index('date')


def load():
    s = surface(); D = by_day(s); px, adj = close()
    p = f'{C}/ideas25_feats.parquet'
    if os.path.exists(p):
        f = pd.read_parquet(p)
    else:
        f = build(D, sorted(D)); f.to_parquet(p)
    return s, D, px, adj, f
