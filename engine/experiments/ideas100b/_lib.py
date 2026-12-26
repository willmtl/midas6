"""Shared helpers for new ideas 2 and 5-14 (engine/reports/new_ideas_2026-12-26.md), 2026-12-26. Cache only, no fetching.
chain(): cached option quotes (15:50 chain_1550 for QQQ/SPY/stocks, 16:15 chain_eod for TQQQ) with spot = the 16:00 close,
Black-Scholes IV / delta from the mid (no dividends, T-bill rate); calls and puts. settle(): the expiry close in entry-day
shares (split factor only). Book: a cash account holding option legs: buys at the ask, sells at the bid, expiry at
intrinsic on the 16:00 close, marked at the mid (intrinsic when a quote is missing). show(): weekly-stream stats per the
house rules (CAGR, Sharpe, max DD, IS 2020-23 / OOS 2024+ Sharpe, Sharpe without the 5 best weeks, worst week, by year)."""
import sys, os, glob
sys.path.insert(0, 'engine/experiments/ideas100')
from h import *          # px, TB, RS, IDX, OUT, fred, row, head, base, sleeve, save, C

def ncdf(x):
    x = np.asarray(x, float); z = np.abs(x) / np.sqrt(2); t = 1 / (1 + 0.3275911 * z)
    y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-z * z)
    return 0.5 * (1 + np.sign(x) * y)

def bs(S, K, T, v, r, cp):
    d1 = (np.log(S / K) + (r + v * v / 2) * T) / (v * np.sqrt(T)); d2 = d1 - v * np.sqrt(T)
    call = S * ncdf(d1) - K * np.exp(-r * T) * ncdf(d2)
    return np.where(cp > 0, call, call - S + K * np.exp(-r * T)), np.where(cp > 0, ncdf(d1), ncdf(d1) - 1)

def ivs(p, S, K, T, r, cp):
    lo, hi = np.full(len(p), 1e-3), np.full(len(p), 4.0)
    for _ in range(36):
        m = (lo + hi) / 2; f = bs(S, K, T, m, r, cp)[0] - p
        hi = np.where(f > 0, m, hi); lo = np.where(f > 0, lo, m)
    return (lo + hi) / 2

def load(tk, src, years=range(2020, 2027)):
    fs = []
    for y in years:
        c = sorted(f for f in glob.glob(f'{C}{src}/{tk}/{y}*.parquet') if 'dte' not in f)
        if c: fs.append(c[-1])
    if not fs and os.path.isdir(f'{C}{src}/{tk}/days'):
        fs = sorted(glob.glob(f'{C}{src}/{tk}/days/*.parquet'))
    return pd.concat(pd.read_parquet(f, columns=['date', 'expiration', 'strike', 'right', 'bid', 'ask']) for f in fs)

def splitg(tk):
    """cumulative split factor G: a price at e in shares of date d = close_e * G_e / G_d."""
    c, a = px(tk, 'close'), px(tk)
    j = (a / a.shift()) / (c / c.shift())
    j = j.where(np.log(j).abs() > .15, 1).fillna(1)
    g = j.cumprod(); g.index = pd.to_datetime(g.index); return g

_CL = {}
def close(tk):
    if tk not in _CL:
        c = px(tk, 'close'); c.index = pd.to_datetime(c.index); _CL[tk] = (c, splitg(tk))
    return _CL[tk]

def settle(tk, d, e):
    c, g = close(tk)
    i = c.index.searchsorted(e, side='right') - 1           # expiry close (last session on or before e)
    if i < 0 or c.index[-1] < e: return np.nan
    return c.iloc[i] * g.iloc[i] / g.asof(d)

def spot(tk, d):
    c, _ = close(tk); return c.get(d, np.nan)

def chain(tk='QQQ', src='chain_1550', dmax=60, lo=.7, hi=1.3, wd=None, rights='PC'):
    """quotes with S, dte, mid, iv, delta (signed). wd: keep only these weekdays. Cached under studies/."""
    key = f"{C}studies/ideas100b_{tk}_{src}_{dmax}_{lo}_{hi}_{''.join(map(str, wd)) if wd else 'all'}_{rights}.parquet"
    if os.path.exists(key):
        return pd.read_parquet(key)
    ch = load(tk, src)
    ch['date'] = pd.to_datetime(ch.date).dt.normalize(); ch['expiration'] = pd.to_datetime(ch.expiration).dt.normalize()
    ch = ch[ch.right.isin(list(rights))]
    if wd: ch = ch[ch.date.dt.weekday.isin(wd)]
    ch['dte'] = (ch.expiration - ch.date).dt.days
    ch = ch[(ch.dte >= 0) & (ch.dte <= dmax)]
    c, _ = close(tk)
    ch['S'] = c.reindex(ch.date).values
    ch = ch[(ch.strike > lo * ch.S) & (ch.strike < hi * ch.S) & (ch.ask > 0)].dropna(subset=['S'])
    ch = ch.drop_duplicates(['date', 'expiration', 'strike', 'right'])
    ch['mid'] = (ch.bid + ch.ask) / 2
    cp = np.where(ch.right == 'C', 1, -1)
    T = np.maximum(ch.dte.values, .3) / 365; r = TB.reindex(ch.date, method='ffill').fillna(0).values * 252
    ch['iv'] = ivs(ch.mid.values, ch.S.values, ch.strike.values, T, r, cp)
    ch['delta'] = bs(ch.S.values, ch.strike.values, T, ch.iv.values, r, cp)[1]
    bad = (ch.iv < .011) | (ch.iv > 3.9)
    ch.loc[bad, ['iv', 'delta']] = np.nan
    ch = ch.reset_index(drop=True)
    os.makedirs(f'{C}studies', exist_ok=True); ch.to_parquet(key)
    return ch

def byday(ch):
    return {d: g.set_index(['expiration', 'strike', 'right']).sort_index() for d, g in ch.groupby('date')}

def nearest_exp(g, d, target, lo=None, hi=None):
    ex = g.index.get_level_values(0).unique()
    dt = (ex - d).days
    m = np.ones(len(ex), bool)
    if lo is not None: m &= dt >= lo
    if hi is not None: m &= dt <= hi
    if not m.any(): return None
    return ex[m][np.abs(dt[m] - target).argmin()]

def by_delta(g, ex, right, dl, bidmin=0.0):
    """row of expiry ex / right whose |delta| is nearest dl (bid > bidmin)."""
    try: x = g.loc[ex].xs(right, level='right')
    except KeyError: return None
    x = x[(x.bid > bidmin) & x.delta.notna()]
    if not len(x): return None
    k = (x.delta.abs() - dl).abs().idxmin()
    return x.loc[k].copy().rename(k) if not isinstance(x.loc[k], pd.DataFrame) else x.loc[k].iloc[0].rename(k)

def quote(Q, d, ex, K, right):
    g = Q.get(d)
    if g is None: return None
    try: return g.loc[(ex, K, right)]
    except KeyError: return None

class Book:
    """option legs in a cash account; qty in underlying shares (+ long, - short). Fills: buy at ask, sell at bid."""
    def __init__(s, tk, Q, cash=1.0):
        s.tk, s.Q, s.cash, s.legs, s.miss = tk, Q, cash, [], 0
    def trade(s, d, ex, K, right, qty, row=None):
        q = row if row is not None else quote(s.Q, d, ex, K, right)
        if q is None:
            S = spot(s.tk, d); p = max(S - K, 0) if right == 'C' else max(K - S, 0); s.miss += 1
        else:
            p = q.ask if qty > 0 else q.bid
        s.cash -= qty * p
        for L in s.legs:
            if L[0] == ex and L[1] == K and L[2] == right:
                L[3] += qty; break
        else:
            s.legs.append([ex, K, right, qty])
        s.legs = [L for L in s.legs if abs(L[3]) > 1e-12]
        return p
    def close_all(s, d, pred=lambda L: True):
        for L in [L for L in s.legs if pred(L)]:
            s.trade(d, L[0], L[1], L[2], -L[3])
    def expire(s, d):
        keep = []
        for L in s.legs:
            if L[0] <= d:
                ST = settle(s.tk, L[0], L[0])
                s.cash += L[3] * (max(ST - L[1], 0) if L[2] == 'C' else max(L[1] - ST, 0))
            else: keep.append(L)
        s.legs = keep
    def mark(s, d):
        v = s.cash
        for ex, K, right, qty in s.legs:
            q = quote(s.Q, d, ex, K, right)
            if q is None:
                S = spot(s.tk, d); v += qty * (max(S - K, 0) if right == 'C' else max(K - S, 0))
            else: v += qty * q.mid
        return v

def sh(s, f=52):
    s = s.dropna()
    return round(s.mean() / s.std() * f ** .5, 2) if len(s) > 5 and s.std() > 0 else np.nan

def show(nm, wk, extra=''):
    wk = wk.dropna(); e = (1 + wk).cumprod(); y = len(wk) / 52
    by = ' '.join(f"{k}:{sh(g):.1f}" for k, g in wk.groupby(wk.index.year))
    t = (f"{nm:46s} CAGR {(e.iloc[-1] ** (1 / y) - 1) * 100:6.2f} Shrp {sh(wk):5.2f} DD {(e / e.cummax() - 1).min() * 100:7.2f}"
         f" | IS {sh(wk[:'2023']):5.2f} OOS {sh(wk['2024':]):5.2f} | -top5wk {sh(wk.drop(wk.nlargest(5).index)):5.2f}"
         f" | worst wk {wk.min() * 100:6.2f} | yrs {by}{extra}")
    OUT.append(t); print(t, flush=True)
    return wk

def say(t):
    OUT.append(t); print(t, flush=True)

def ret_weeks(eq):
    """weekly returns of a Friday-marked equity series."""
    return eq.pct_change().dropna()

def stack_weekly(D):
    EQ = (1 + RS).cumprod()
    return EQ.reindex(EQ.index.union(D)).ffill().reindex(D).pct_change()
