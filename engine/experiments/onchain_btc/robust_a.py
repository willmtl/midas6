exec(open('test_a.py').read().split("PER = {")[0])
PER = {'2014-19': ('2014', '2019'), '2020-23': ('2020', '2023'), '2024+': ('2024', '2026')}
def strat(sig):
    pos = sig.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001
def sh(x): return x.mean() / x.std() * np.sqrt(365)
def row(n, sig):
    x = strat(sig); yr = x['2014':].groupby(x['2014':].index.year).apply(lambda v: ((1 + v).prod() - 1) * 100)
    print(f"{n:44s} " + ' '.join(f"{k} {sh(x[a:b]):5.2f}" for k, (a, b) in PER.items()) + "  | yearly %: " + ' '.join(f"{v:4.0f}" for v in yr))
print("years: " + ' '.join(str(y) for y in range(2014, 2027)))
row('trend 20d (current)', trend)
for n in (90, 120, 150, 180, 240, 365):
    row(f'NUPL > SMA{n}', NUPL > NUPL.rolling(n).mean())
for n in (180,):
    row(f'trend AND NUPL > SMA{n}', trend & (NUPL > NUPL.rolling(n).mean()))
print('-- controls: is it just a price moving average?')
for n in (90, 180, 365):
    row(f'price > SMA{n}', P > P.rolling(n).mean())
row('trend AND price > SMA180', trend & (P > P.rolling(180).mean()))
row('MVRV > its SMA180', MV > MV.rolling(180).mean())
row('BCI > 4y median', pl > pl.rolling(1460, min_periods=365).median())
row('trend AND BCI > 4y median', trend & (pl > pl.rolling(1460, min_periods=365).median()))
s180 = NUPL > NUPL.rolling(180).mean(); print(f"NUPL>SMA180 vs price>SMA180 same-day agreement {(s180 == (P > P.rolling(180).mean()))['2014':].mean():.0%}; switches/yr NUPL {s180.astype(int).diff().abs()['2014':].sum()/13:.1f}")
pd.concat({'btc_ret': r, 'trend': trend, 'nupl_sma180': s180}, axis=1).to_parquet('btc_signals.parquet')
