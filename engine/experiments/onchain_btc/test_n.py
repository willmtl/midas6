# Threshold crosses on the remaining charts of both CryptoQuant dashboards. Pick threshold + direction in-sample, judge out of sample.
exec(open("test_m.py").read().split("\nrows = []")[0])
z = lambda s, n=365: (s - s.rolling(n, min_periods=200).mean()) / s.rolling(n, min_periods=200).std()
MVv = B.CapMVRVCur.reindex(idx); pl = (z(NUPL.reindex(idx)) + z(MVv)) / 2
usd = pd.read_parquet('cm_usdt.parquet').CapMrktCurUSD.reindex(idx)
a14 = lambda s_: s_.ewm(alpha=1/14, adjust=False).mean(); atr = a14(tr); pdi_ = 100 * a14(pdm) / atr; mdi_ = 100 * a14(mdm) / atr; adx_ = a14(100 * (pdi_ - mdi_).abs() / (pdi_ + mdi_))
gkv = np.sqrt((0.5 * np.log(O.High / O.Low) ** 2 - (2 * np.log(2) - 1) * np.log(O.Close / O.Open) ** 2).rolling(30).mean() * 365).reindex(idx)
K = pd.read_parquet('bn_klines.parquet'); tkr_ = (K.taker_buy / K.vol).reindex(idx)
pr_ = lambda s_, n=365: s_.rolling(n, min_periods=120).rank(pct=True)
sth_rp = bg('sth-realized-price'); lth_rp = bg('lth-realized-price'); cdd_ = bg('cdd'); sp_ = bg('supply-profit')
GROUPS = {
 'long history (pick 2014-19, judge 2020-26, 90d)': (('2014', '2019'), ('2020', '2026'), 90, {
   'Bitcoin Composite Index (NUPL+MVRV z)': pl, 'Bull-Bear cycle (BCI 30d - 365d)': pl.rolling(30).mean() - pl.rolling(365).mean(),
   'USDT market cap 30d change': usd.pct_change(30), 'Garman-Klass vol 30d': gkv, 'ADX(14)': adx_, '+DI minus -DI': pdi_ - mdi_,
   'investor cap ratio (= MVRV)': MVv, 'adjusted MVRV z (365d)': z(MVv), 'NUPL z (365d)': z(NUPL.reindex(idx)), 'miner revenue / 365d (Puell w/ fees)': ((B.IssTotUSD + B.FeeTotNtv * B.PriceUSD).reindex(idx)) / ((B.IssTotUSD + B.FeeTotNtv * B.PriceUSD).reindex(idx)).rolling(365).mean()}),
 'Binance 2017-21 history (pick to 2021, judge 2022-26, 90d)': (('2017-09', '2021'), ('2022', '2026'), 90, {
   'taker buy ratio 30d': tkr_.rolling(30).mean(), 'taker buy ratio 7d vs 90d': tkr_.rolling(7).mean() - tkr_.rolling(90).mean(), 'funding 7d': fund.rolling(7).mean(), 'funding 30d': fund.rolling(30).mean()}),
 'futures archive 2021-12+ (pick 2022-23, judge 2024-26, 30d)': (('2022', '2023'), ('2024', '2026'), 30, {
   'all-account long/short ratio': gls, 'L/S vs its 90d avg': gls / gls.rolling(90).mean(), 'top-trader L/S': tls, 'OI 7d change': oich, 'futures sentiment index': sent, 'futures power 30d change': power.diff(30)}),
 'BGeometrics 2022-12+ (pick 2023-24, judge 2025-26, 30d)': (('2023', '2024'), ('2025', '2026'), 30, {
   'STH SOPR': bg('sth-sopr').rolling(7).mean(), 'LTH SOPR': bg('lth-sopr').rolling(7).mean(), 'SOPR': bg('sopr').rolling(7).mean(), 'STH MVRV': bg('sth-mvrv'), 'LTH MVRV': bg('lth-mvrv'),
   'VDD multiple': bg('vdd-multiple'), 'CDD z (365d)': z(cdd_.rolling(7).mean()), 'supply in profit / 90d avg': sp_ / sp_.rolling(90).mean(), 'RHODL ratio': bg('rhodl-ratio'), 'NVTS': bg('nvts'),
   'STH realized price drawdown': sth_rp / sth_rp.cummax() - 1, 'LTH realized price 30d change': lth_rp.pct_change(30), 'binary CDD 30d share': (cdd_ > cdd_.rolling(365, min_periods=200).mean()).astype(float).rolling(30).mean(),
   'STH SOPR multiple (real)': mult, 'LTH/STH SOPR ratio': bg('lth-sopr').rolling(7).mean() / bg('sth-sopr').rolling(7).mean()}),
}
allrows = []
for gname, ((a1, b1), (a2, b2), Hd, IND2) in GROUPS.items():
    frH = (p.shift(-Hd - 1) / p.shift(-1) - 1); mi = pd.Series((idx >= a1) & (idx <= pd.Timestamp(b1) + pd.offsets.YearEnd(0)), idx); mo = pd.Series((idx >= a2), idx)
    cool = 30 if Hd >= 90 else 14; base_is, base_os = frH[mi].mean(), frH[mo].mean()
    print(f"\n== {gname}: any-day {Hd}d return in-sample {base_is:+.1%}, out of sample {base_os:+.1%}")
    for n, s in IND2.items():
        s = s.squeeze() if isinstance(s, pd.DataFrame) else s; s = s.reindex(idx); si = s[mi]
        if si.notna().sum() < 150: print(f"   {n}: not enough in-sample data"); continue
        best = None
        for q in si.quantile(np.arange(.1, 1, .1)).values:
            for d in ('up', 'down'):
                c = ((s > q) & (s.shift(1) <= q)) if d == 'up' else ((s < q) & (s.shift(1) >= q))
                f = frH.reindex(events(c, mi, cool)).dropna()
                if len(f) >= 4 and (best is None or f.mean() - base_is > best[0]): best = (f.mean() - base_is, q, d, len(f), (f > 0).mean())
        if best is None: print(f"   {n}: too few crosses"); continue
        e_is, q, d, n_is, w_is = best
        c = ((s > q) & (s.shift(1) <= q)) if d == 'up' else ((s < q) & (s.shift(1) >= q)); f2 = frH.reindex(events(c, mo, cool)).dropna()
        e_os = f2.mean() - base_os if len(f2) else np.nan; keep = len(f2) >= 4 and e_os > 0
        allrows.append(dict(group=gname.split(' (')[0], indicator=n, rule=f"cross {d} {q:.3g}", n_is=n_is, edge_is=e_is, n_os=len(f2), edge_os=e_os, win_os=(f2 > 0).mean() if len(f2) else np.nan, kept=keep))
        print(f"   {n:42s} cross {d:4s} {q:10.3g}  in-sample n {n_is:2d} edge {e_is:+6.1%}  |  out n {len(f2):2d} edge {e_os:+6.1%} win {((f2 > 0).mean() if len(f2) else 0):4.0%}  {'KEPT' if keep else ''}")
T = pd.DataFrame(allrows); T.to_csv('cross_scan_dash.csv', index=False)
print(f"\nkept out of sample: {T.kept.sum()} of {len(T)} (luck ~{len(T) / 2:.0f})")
