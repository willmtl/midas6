"""List 12 #23: first month of options on newly optionable stocks. Data from new_listing_fetch.py (seeded sample).
First week = the first 5 sessions with a two-sided ATM quote after the listing date. ATM IV = Black-Scholes IV of the call
and put mid nearest spot on the expiration nearest 30 DTE (14-70), median over the first week (EOD quotes; shortcut: no
dividends, r = 0). Pre RV = realized vol of the 20 sessions before the first week (>= 10 needed). Targets after the
first week: realized vol next 21 and 63 sessions, max drawdown next 63 sessions (close to close).
Question: does first-week IV (or IV / pre RV) predict later risk beyond pre RV? Controls: names with established chains
(chain_eod store, 210 names) on the same first-week dates, the 3 closest in pre RV (shortcut: no size match; the
established universe is large caps), same IV and target definitions.
  deck-stack exec backend -- timeout 3600 env PYTHONPATH=/app python -u engine/experiments/list12/new_listing_test.py"""
import numpy as np
import pandas as pd
import engine.data as D
from engine.vol import implied_vol

OUT = D.ROOT / 'new_listings'
BARS = {}


def bars(tk):
    if tk not in BARS:
        fs = sorted((D.ROOT / 'bars').glob(f'{tk}_*.parquet'), key=lambda p: (p.stem.split('_')[-1], -int(p.stem.split('_')[1][:4])))
        b = pd.read_parquet(fs[-1]) if fs else None
        if b is not None:
            b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
            b = b[['close', 'adj_close']].dropna()
        BARS[tk] = b
    return BARS[tk]


def atm_iv(c, S, d):
    g = c[c.date == d]
    if not len(g):
        return np.nan
    dte = (g.expiration - d).dt.days
    g = g[(dte >= 14) & (dte <= 70) & (g.bid > 0) & (g.ask > g.bid)]
    if not len(g):
        return np.nan
    e = g.expiration.iloc[((g.expiration - d).dt.days - 30).abs().argmin()]
    g = g[g.expiration == e]
    k = g.strike.iloc[(g.strike - S).abs().argmin()]
    if abs(k / S - 1) > 0.10:
        return np.nan
    T = (e - d).days / 365
    v = [float(implied_vol((r.bid + r.ask) / 2, S, k, T, r.right)) for r in g[g.strike == k].itertuples()]
    v = [x for x in v if np.isfinite(x) and 0.01 < x < 4.9]
    return np.mean(v) if v else np.nan


def targets(b, d):
    b = b.adj_close                                              # split-safe returns
    i = b.index.searchsorted(d, 'right')
    pre = np.log(b.iloc[max(0, i - 21):i]).diff().dropna()
    f = b.iloc[i - 1:i + 63]
    r = np.log(f).diff().dropna()
    if len(pre) < 10 or len(r) < 63:
        return None
    return dict(pre=pre.std() * 252 ** .5, rv21=r.iloc[:21].std() * 252 ** .5, rv63=r.std() * 252 ** .5,
                dd63=(f / f.cummax() - 1).min())


def event(tk, c):
    b = bars(tk)
    if b is None or not len(c):
        return None
    ivs, days = [], []
    for d in sorted(c.date.unique()):
        d = pd.Timestamp(d)
        if d not in b.index:
            continue
        v = atm_iv(c, b.close[d], d)
        if np.isfinite(v):
            ivs.append(v); days.append(d)
        if len(ivs) == 5:
            break
    if len(ivs) < 3:
        return None
    t = targets(b, days[-1])
    return None if t is None else dict(tk=tk, d=days[-1], iv=np.median(ivs), **t)


CH = {}


def chain(tk, y):
    if (tk, y) not in CH:
        fs = sorted((D.ROOT / 'chain_eod' / tk).glob(f'{y}*.parquet'))   # on disk only (chain_eod() refetches the running year)
        fs = [f for f in fs if 'dte' not in f.stem]
        CH[(tk, y)] = pd.read_parquet(fs[-1]).astype({'date': 'datetime64[ns]', 'expiration': 'datetime64[ns]'}) if fs else pd.DataFrame()
    return CH[(tk, y)]


def controls(E):
    names = [p.name for p in (D.ROOT / 'chain_eod').iterdir()]
    pre = {}
    for tk in names:
        b = bars(tk)
        if b is not None:
            pre[tk] = (np.log(b.adj_close).diff().rolling(20).std() * 252 ** .5)
    pre = pd.DataFrame(pre)
    rows = []
    for ev in E.itertuples():
        if ev.d not in pre.index:
            continue
        p = pre.loc[ev.d].dropna()
        for tk in (p - ev.pre).abs().nsmallest(3).index:
            b = bars(tk); c = chain(tk, ev.d.year)
            if not len(c):
                continue
            v = atm_iv(c, b.close[ev.d], ev.d); t = targets(b, ev.d)
            if np.isfinite(v) and t:
                rows.append(dict(tk=tk, ev=ev.tk, d=ev.d, iv=v, **t))
        if len(CH) > 60:
            CH.clear()
    return pd.DataFrame(rows)


def fit(R, lab):
    out = [f"\n{lab}: n {len(R)}"]
    for per, m in (('all', slice(None)), ('IS 2020-23', R.d < '2024'), ('OOS 2024+', R.d >= '2024')):
        g = R.loc[m] if not isinstance(m, slice) else R
        if len(g) < 10:
            out.append(f"   {per}: n {len(g)} (too few)"); continue
        sc = lambda a, b: g[a].rank().corr(g[b].rank())
        X = np.c_[np.ones(len(g)), np.log(g.pre), np.log(g.iv)]
        bt = np.linalg.lstsq(X, np.log(g.rv63), rcond=None)[0]
        e_pre = np.log(g.rv63) - np.log(g.pre); e_iv = np.log(g.rv63) - np.log(g.iv)
        out.append(f"   {per}: n {len(g)} | rank corr with RV63: pre RV {sc('pre', 'rv63'):+.2f}, IV {sc('iv', 'rv63'):+.2f} | with DD63: pre RV {sc('pre', 'dd63'):+.2f} IV {sc('iv', 'dd63'):+.2f} "
                   f"| log RV63 on log preRV + log IV: {bt[1]:+.2f} / {bt[2]:+.2f} | median abs log error preRV {e_pre.abs().median():.2f} IV {e_iv.abs().median():.2f} "
                   f"| median IV/preRV {np.median(g.iv / g.pre):.2f} IV/RV63 {np.median(g.iv / g.rv63):.2f}")
        q = pd.qcut(g.iv / g.pre, 3, labels=['low', 'mid', 'high'])
        for lv, h in g.groupby(q, observed=True):
            k = max(1, len(h) // 10)
            dd = h.dd63.sort_values()
            out.append(f"      IV/preRV {lv}: n {len(h)} RV63/preRV median {np.median(h.rv63 / h.pre):.2f} | DD63 median {h.dd63.median():+.1%} "
                       f"p10 {h.dd63.quantile(.1):+.1%} worst {h.dd63.min():+.1%} | DD63 median without the worst 10% {dd.iloc[k:].median():+.1%}")
    return out


if __name__ == '__main__':
    R = pd.read_parquet(OUT / 'roots.parquet')
    E = []
    for f in sorted((OUT / 'eod').glob('*.parquet')):
        c = pd.read_parquet(f)
        if len(c):
            c['date'] = pd.to_datetime(c.date); c['expiration'] = pd.to_datetime(c.expiration)
            e = event(f.stem, c)
            if e:
                E.append(e)
    E = pd.DataFrame(E)
    out = [f"roots with first expiration 2020-03..2026-09 and bars on disk: {len(R)}; listing year counts {R.listed.dt.year.value_counts().sort_index().to_dict()}",
           f"sampled chains fetched: {len(list((OUT / 'eod').glob('*.parquet')))}; events with >= 3 first-week IVs and 63 sessions after: {len(E)}"]
    out += fit(E, 'New listings')
    C = controls(E)
    out += fit(C, 'Established-chain controls (3 per event, closest pre RV, same date)')
    if len(C):
        M = E.set_index('tk')[['iv', 'pre', 'rv63', 'dd63']].join(C.groupby('ev')[['iv', 'pre', 'rv63', 'dd63']].median(), rsuffix='_c', how='inner')
        out.append(f"\nPaired (event vs its controls' median), n {len(M)}: IV/preRV new {np.median(M.iv / M.pre):.2f} vs controls {np.median(M.iv_c / M.pre_c):.2f}; "
                   f"RV63/preRV new {np.median(M.rv63 / M.pre):.2f} vs {np.median(M.rv63_c / M.pre_c):.2f}; DD63 new {M.dd63.median():+.1%} vs {M.dd63_c.median():+.1%}; "
                   f"IV/RV63 new {np.median(M.iv / M.rv63):.2f} vs {np.median(M.iv_c / M.rv63_c):.2f}")
    E.to_csv(OUT / 'events.csv'); C.to_csv(OUT / 'controls.csv')
    print('\n'.join(out)); open('engine/reports/new_option_listings.txt', 'w').write(__doc__ + '\n' + '\n'.join(out) + '\n')
