"""TEST B: skip filter on the buyback DAY TRADE ALONE (not the full strategy). Features as in ideas100d/n355_365.py, prices from Yahoo.
355: 5-session run-up to the filing-session close >= +8%. 365: sector ETF open gap same sign and >= 50% of the stock's gap (saved gap column, as there).
Combined skip = either one true. As in n365x.py an unknown feature never triggers a skip in the main strategy; here comparisons use only events
where the feature is known (combined: both known). Yahoo open-to-close excess more than 1 pp away from the saved oc = unknown."""
import json, re, numpy as np, pandas as pd, pathlib
H = pathlib.Path('engine/experiments/buyback_verify'); C = H / 'cache'
M = json.load(open(H / 'cik_map.json')); SUB = {}
for t, c in M.items():
    f = C / f'sec/sub_{c}.json'
    if f.exists(): SUB[t] = json.load(open(f))
OLD = json.load(open(H / 'name_ok.json'))                 # tickers no longer in the SEC record, confirmed by company name
def ok(t):
    return t in SUB and (t in [x.replace('-', '.') for x in SUB[t]['tickers']] or t in SUB[t]['tickers'] or t in OLD)
CIK = {t: M[t] for t in M if ok(t)}; SIC = {str(M[t]): SUB[t]['sic'] or 0 for t in CIK}
src = open('engine/experiments/ideas100d/n339_347.py').read()
exec(src[src.index("XLC_ = {"):src.index("pb['etf'] = ")])   # the original sec_etf()
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
S = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc']).reset_index(drop=True); S['x'] = S.oc - .001
PX = {f.stem: pd.read_parquet(f) for f in (C / 'px').glob('*.parquet')}
for b in PX.values(): b.index = pd.to_datetime(b.index).tz_localize(None).normalize()
spy = PX['SPY']
def feat(r):
    o = dict(ru5=np.nan, eg=np.nan, yoc=np.nan, ygap=np.nan, etf=sec_etf(r.ticker), why='ok')
    b = PX.get(r.ticker)
    if b is None: return {**o, 'why': 'no Yahoo prices'}
    i = int(b.index.searchsorted(r.filed, 'right')) - 1
    if i < 5 or i + 1 >= len(b) or (r.filed - b.index[i]).days > 7: return {**o, 'why': 'Yahoo history misses the date'}
    td = b.index[i + 1]; c = b.Close.values
    if td not in spy.index: return {**o, 'why': 'date'}
    o['yoc'] = c[i + 1] / b.Open.values[i + 1] - spy.Close[td] / spy.Open[td]
    o['ygap'] = b.Open.values[i + 1] / c[i] - 1
    if not abs(o['yoc'] - r.oc) <= .01: return {**o, 'why': 'open-to-close mismatch > 1 pp'}
    o['ru5'] = c[i] / c[i - 5] - 1
    e = PX.get(o['etf'])
    if e is not None and td in e.index and e.index.get_loc(td) > 0:
        o['eg'] = e.Open[td] / e.Close.values[e.index.get_loc(td) - 1] - 1
    return o
S = pd.concat([S, pd.DataFrame([feat(r) for r in S.itertuples()])], axis=1)
print("BUYBACK DAY TRADE ALONE, not the full strategy\nevents", len(S), "| price status:", S.why.value_counts().to_dict())
z = S[S.yoc.notna()]; print(f"Yahoo vs saved oc: n {len(z)}, median abs diff {100*(z.yoc-z.oc).abs().median():.3f} pp; mismatch > 1 pp: {((z.yoc-z.oc).abs()>.01).sum()}")
z = S[S.why == 'ok']; print(f"Yahoo vs saved gap on matched: median abs diff {100*(z.ygap-z.gap).abs().median():.3f} pp, > 1 pp apart: {((z.ygap-z.gap).abs()>.01).sum()}")
print("company ID confirmed for", S.ticker.map(ok).sum(), "events; no sector ETF from SIC:", int(S.etf.isna().sum()))
S['f355'] = (S.ru5 >= .08).astype(float).where(S.ru5.notna())
S['f365'] = ((np.sign(S.eg) == np.sign(S.gap)) & (S.eg.abs() >= .5 * S.gap.abs())).astype(float).where(S.eg.notna() & S.gap.notna())
S['comb'] = np.maximum(S.f355, S.f365).where(S.f355.notna() & S.f365.notna())
PER = {'2016-2019': S.filed < '2020', '2020-2023': (S.filed >= '2020') & (S.filed < '2024'), '2024+': S.filed >= '2024'}
def d(v): return f"n {len(v):3d} mean {100*v.mean():+.2f}% med {100*v.median():+.2f}% w/o best 5 {100*np.sort(v)[:-5].mean() if len(v)>5 else np.nan:+.2f}%"
def ci(g, f, B=10000):
    a = g.assign(s=g[f] * g.x, k=(1 - g[f]) * g.x, ns=g[f], nk=1 - g[f]).groupby('filed')[['s', 'k', 'ns', 'nk']].sum().values
    b = a[np.random.default_rng(0).integers(0, len(a), (B, len(a)))].sum(1)
    with np.errstate(all='ignore'): v = b[:, 0] / b[:, 2] - b[:, 1] / b[:, 3]
    return np.nanpercentile(v, [2.5, 97.5]) * 100
for f, nm in (('comb', '365 + 355 combined'), ('f355', '355 alone: run-up >= 8%'), ('f365', '365 alone: sector-driven gap')):
    print(f"\n=== {nm} (skipped minus kept; negative = the filter skips worse trades)")
    for p, m in PER.items():
        g = S[m & S[f].notna()]; s, k = g[g[f] == 1].x, g[g[f] == 0].x
        print(f" {p}: known {len(g)} of {int(m.sum())}\n   skipped {d(s)}\n   kept    {d(k)}")
        if len(s) >= 2: lo, hi = ci(g, f); print(f"   difference {100*(s.mean()-k.mean()):+.2f} pp, 95% CI by filing day [{lo:+.2f}, {hi:+.2f}]")
print("\n=== placebo: combined rule vs 5,000 random skips of the same count (events with both features known)")
for p, m in PER.items():
    g = S[m & S.comb.notna()]; x = g.x.values; n = int(g.comb.sum()); rng = np.random.default_rng(1)
    q = np.array([np.delete(x, rng.choice(len(x), n, replace=False)).sum() for _ in range(5000)]); real = g[g.comb == 0].x.sum()
    lg = np.log1p(x); ql = np.array([np.delete(lg, rng.choice(len(x), n, replace=False)).sum() for _ in range(5000)])
    print(f" {p}: skips {n} of {len(g)}; no skip total {100*x.sum():+.1f}%, rule {100*real:+.1f}%, random median {100*np.median(q):+.1f}%; percentile {100*(q<real).mean():.1f} (compounded: {100*(ql<lg[(g.comb==0).values].sum()).mean():.1f})")
S.to_csv(H / 'test_b_rows.csv', index=False)
