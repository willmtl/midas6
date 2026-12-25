# Threshold-cross entries for every indicator with long history. Threshold and direction chosen on 2014-2019, judged 2020-2026.
exec(open("test_j.py").read().split("\nS = {")[0])
pm_ = (p / p.rolling(155).mean()); pmult = pm_.rolling(30).mean() / pm_.rolling(365).mean()
nf = (B.FlowInExNtv - B.FlowOutExNtv).reindex(idx).rolling(7).sum(); ex = B.SplyExNtv.reindex(idx)
issd = B.IssTotUSD.reindex(idx); puell = issd / issd.rolling(365).mean(); hrt = B.HashRate.reindex(idx)
IND = {'NUPL': NUPL.reindex(idx), 'MVRV': B.CapMVRVCur.reindex(idx), 'MVRV Z-score': mvz, 'NUPL minus its 180d avg': NUPL.reindex(idx) - NUPL.reindex(idx).rolling(180).mean(),
       'Mayer multiple (p / 200d)': p / ma(200), 'price / 200-week MA': p / ma(1400), 'power-law ratio': p / plaw, 'thermocap multiple': thermo,
       'Puell multiple': puell, 'hash ribbon (30d / 60d hashrate)': hrt.rolling(30).mean() / hrt.rolling(60).mean(), 'STH SOPR multiple proxy': pmult,
       'RSI(14)': rsi14, 'price / 20d ago': p / p.shift(20), 'drawdown from ATH': p / p.cummax() - 1, 'price / 155d avg (STH cost)': pm_,
       'Mayer of realized price (rp / rp 200d)': rp / rp.rolling(200).mean(), 'exchange supply 30d change': ex.pct_change(30), 'exchange netflow 7d (BTC)': nf,
       'active addresses 30d / 365d': aa.rolling(30).mean() / aa.rolling(365).mean(), '1y Sharpe of BTC': r.rolling(365).mean() / r.rolling(365).std() * np.sqrt(365),
       '30d realized vol': r.rolling(30).std() * np.sqrt(365), 'golden ratio (p / 350d MA)': p / ma(350), 'Pi cycle ratio (111d / 2x350d)': ma(111) / (2 * ma(350)),
       'Fear & Greed (2018+)': FG, 'funding 7d (2019+)': fund.rolling(7).mean(), 'DXY / 50d': FR.DTWEXBGS / FR.DTWEXBGS.rolling(50).mean()}
H = 90; fr = (p.shift(-H - 1) / p.shift(-1) - 1)                 # buy next day, hold 90 days
IS, OOS = (idx >= '2014-01-01') & (idx <= '2019-12-31'), (idx >= '2020-01-01')
def events(m, mask, cool=30):
    out, last = [], None
    for t in idx[(m & mask).fillna(False).values]:
        if last is None or (t - last).days > cool: out.append(t)
        last = t
    return out
rows = []
for n, s in IND.items():
    s = s.reindex(idx); qs = s[IS].quantile(np.arange(.1, 1, .1)).values if s[IS].notna().sum() > 300 else s[(idx >= '2018') & (idx < '2021')].quantile(np.arange(.1, 1, .1)).values
    base_is = fr[IS].mean(); best = None
    for q in qs:
        for d in ('up', 'down'):
            c = ((s > q) & (s.shift(1) <= q)) if d == 'up' else ((s < q) & (s.shift(1) >= q))
            ev = events(c, pd.Series(IS, idx)); f = fr.reindex(ev).dropna()
            if len(f) >= 5 and (best is None or f.mean() - base_is > best[0]): best = (f.mean() - base_is, q, d, len(f), f.mean(), (f > 0).mean())
    if best is None: continue
    _, q, d, n_is, m_is, w_is = best
    c = ((s > q) & (s.shift(1) <= q)) if d == 'up' else ((s < q) & (s.shift(1) >= q))
    f2 = fr.reindex(events(c, pd.Series(OOS, idx))).dropna()
    rows.append(dict(indicator=n, rule=f"cross {d} {q:.3g}", n_IS=n_is, IS_90d=m_is, IS_edge=m_is - base_is, IS_win=w_is,
                     n_OOS=len(f2), OOS_90d=f2.mean() if len(f2) else np.nan, OOS_edge=(f2.mean() - fr[OOS].mean()) if len(f2) else np.nan, OOS_win=(f2 > 0).mean() if len(f2) else np.nan))
T = pd.DataFrame(rows).sort_values('OOS_edge', ascending=False); pd.set_option('display.width', 220); pd.set_option('display.max_colwidth', 40)
print(f"90-day return after a cross (buy next day). Any day: 2014-19 {fr[IS].mean():+.1%}, 2020-26 {fr[OOS].mean():+.1%} (win {(fr[OOS] > 0).mean():.0%})")
fmt = T.copy()
for c in ('IS_90d', 'IS_edge', 'OOS_90d', 'OOS_edge'): fmt[c] = fmt[c].map(lambda v: f"{v:+.0%}")
for c in ('IS_win', 'OOS_win'): fmt[c] = fmt[c].map(lambda v: f"{v:.0%}")
print(fmt.to_string(index=False)); T.to_csv('cross_scan.csv', index=False)
print(f"\nkept edge out of sample (OOS edge > 0 and n_OOS >= 4): {((T.OOS_edge > 0) & (T.n_OOS >= 4)).sum()} of {len(T)}; a coin flip would give ~{len(T) / 2:.0f}")
