"""Weekly put cycles from cached chains for the options ideas (1-14) of the 100-ideas batch, 2026-12-25.
Each Friday (entry at that day's chain: 15:50 NBBO for QQQ/IBIT, 16:15 EOD for the rest) take the expiration 5-9 days
out; every put 75-102% of spot with mid > 0.02 gets Black-Scholes IV and delta (no dividends) at the 16:00 close spot.
Cycle return = (mid - max(K - S_expiry, 0)) / K, cash-secured; settled on the unadjusted close.
shortcut: fills at mid; same for every variant, so only the comparison between variants is meaningful."""
import os
from math import erf
from h import *

def ncdf(x):
    return 0.5 * (1 + np.vectorize(erf)(x / 2 ** .5))

def bsp(S, K, T, v, r):
    S, K, T, v, r = (np.asarray(a, float) for a in (S, K, T, v, r))
    d1 = (np.log(S / K) + (r + v * v / 2) * T) / (v * np.sqrt(T)); d2 = d1 - v * np.sqrt(T)
    return K * np.exp(-r * T) * ncdf(-d2) - S * ncdf(-d1), ncdf(d1) - 1

def iv(p, S, K, T, r):
    lo, hi = np.full(len(p), 1e-3), np.full(len(p), 4.0)
    for _ in range(40):
        m = (lo + hi) / 2; f = bsp(S, K, T, m, r)[0] - p
        hi = np.where(f > 0, m, hi); lo = np.where(f > 0, lo, m)
    return (lo + hi) / 2

def load(tk, src, years=range(2020, 2027)):
    if os.path.isdir(f'{C}{src}/{tk}/days') and not glob.glob(f'{C}{src}/{tk}/20*.parquet'):
        return pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(f'{C}{src}/{tk}/days/*.parquet')))
    fs = []
    for y in years:
        c = sorted(f for f in glob.glob(f'{C}{src}/{tk}/{y}*.parquet') if 'dte' not in f)
        if c: fs.append(c[-1])
    return pd.concat(pd.read_parquet(f) for f in fs)

def cycles(tk, src='chain_1550', lo=5, hi=9, wd=4):
    path = f'{C}studies/ideas100_cyc_{tk}_{src}_{lo}_{hi}_{wd}.parquet'
    if os.path.exists(path):
        return pd.read_parquet(path)
    ch = load(tk, src); ch = ch[ch.right == 'P'].copy()
    ch['date'] = pd.to_datetime(ch.date).dt.normalize(); ch['expiration'] = pd.to_datetime(ch.expiration).dt.normalize()
    ch = ch[ch.date.dt.weekday == wd]
    ch['dte'] = (ch.expiration - ch.date).dt.days
    ch = ch[(ch.dte >= lo) & (ch.dte <= hi)]
    ch = ch[ch.dte == ch.groupby('date').dte.transform(lambda d: d.iloc[(d - 7).abs().argmin()])]
    cl = px(tk, 'close'); cl.index = pd.to_datetime(cl.index)
    ch['S'] = cl.reindex(ch.date).values
    af = px(tk) / cl                                                   # split (and dividend) factor: settle in entry-day shares
    ix = cl.index.union(ch.expiration.unique())
    ch['ST'] = (cl * af).reindex(ix).ffill().reindex(ch.expiration).values / af.reindex(ch.date).values
    ch['mid'] = (ch.bid + ch.ask) / 2
    ch = ch[(ch.mid > 0.02) & (ch.strike > 0.75 * ch.S) & (ch.strike < 1.02 * ch.S) & (ch.ask > 0)].dropna(subset=['S', 'ST'])
    ch = ch[ch.expiration <= cl.index[-1]]
    T = ch.dte.values / 365; r = TB.reindex(ch.date, method='ffill').fillna(0).values * 252
    ch['iv'] = iv(ch.mid.values, ch.S.values, ch.strike.values, T, r)
    ch['delta'] = bsp(ch.S.values, ch.strike.values, T, ch.iv.values, r)[1]
    ch['ret'] = (ch.mid - np.maximum(ch.strike - ch.ST, 0)) / ch.strike
    ch = ch[(ch.iv > 0.011) & (ch.iv < 3.9)].reset_index(drop=True)
    ch.to_parquet(path)
    return ch

def pick(ch, d=0.20, by=None):
    """one put per cycle: |delta| nearest d (or the row maximising `by` within 0.15-0.25 delta when by is given)."""
    if by is None:
        return ch.loc[(ch.delta.abs() - d).abs().groupby(ch.date).idxmin()].set_index('date')
    w = ch[(ch.delta.abs() >= .15) & (ch.delta.abs() <= .25)]
    return w.loc[w.groupby('date')[by].idxmax()].set_index('date')

def wk(nm, s, qw=None):
    """weekly cycle stats. s: one row per entry date with ret (and ST/S)."""
    r = s.ret
    e = (1 + r).cumprod(); y = len(r) / 52
    def sh(x): return round(x.mean() / x.std() * 52 ** .5, 2) if len(x) > 5 else np.nan
    dn = r[s.ST < s.S]
    t = (f"{nm:44s} n {len(r):3d} CAGR {(e.iloc[-1] ** (1 / y) - 1) * 100:6.2f} Shrp {sh(r):5.2f} DD {(e / e.cummax() - 1).min() * 100:7.2f}"
         f" | med {r.median() * 100:5.2f} p5 {r.quantile(.05) * 100:6.2f} worst {r.min() * 100:6.2f} | down-wk mean {dn.mean() * 100:6.2f}"
         f" assign {(s.ST < s.strike).mean() * 100:4.1f}% | IS Shrp {sh(r[:'2023']):5.2f} OOS {sh(r['2024':]):5.2f}")
    OUT.append(t); print(t, flush=True)
    return r
