# All dashboard signals (full history 2014+), every 1-3 signal AND combination and k-of-n votes. Pick on 2014-2021, judge 2022+.
exec(open('test_c.py').read().split("S = {")[0])
import itertools
def di(n=14):
    a_ = lambda s: s.ewm(alpha=1/n, adjust=False).mean(); at = a_(tr); return 100 * a_(pdm) / at > 100 * a_(mdm) / at
mvz = (B.CapMrktCurUSD - B.CapMrktCurUSD / B.CapMVRVCur).reindex(idx) / B.CapMrktCurUSD.reindex(idx).expanding(365).std()
gkm = gk < gk.rolling(365).median()
SIG = {
 'trend20': trend, 'NUPL>sma180': NUPL > NUPL.rolling(180).mean(), 'DI+>DI-': di(14), 'BCI>median': pl > pl.rolling(1460, min_periods=365).median(),
 'NUPL>0': NUPL > 0, 'BullBear 30>365': pl.rolling(30).mean() > pl.rolling(365).mean(), 'ExSupply falling': ex.diff(30) < 0,
 'Netflow<0': nf.rolling(7).sum() < 0, 'Puell>1': puell > 1, 'HashRibbon': hr.rolling(30).mean() > hr.rolling(60).mean(),
 'Vol<median': rv < rv.rolling(365).median(), 'GKvol<median': gkm, 'Sharpe1y>0': shp > 0, 'USDT up': usd.pct_change(30) > 0,
 'ADX>25&DI': (adx > 25) & (pdi > mdi), 'DD>-20%': dd > -.2, 'price>155d': P > P.rolling(155).mean(), 'MVRVz<5': mvz < 5,
 'Taker>90d': tk.rolling(7).mean() > tk.rolling(90).mean(),   # 2017+
}
SIG = {k: v.reindex(idx).fillna(False).astype(bool) for k, v in SIG.items()}
rr = r.values; ix = idx
def ret(s):
    pos = s.astype(float).shift(1).fillna(0).values; return pos * rr - np.abs(np.diff(pos, prepend=0)) * .001
def sh(x): return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else -9
m1 = (ix >= '2014-01-01') & (ix <= '2021-12-31'); m2 = ix >= '2022-01-01'; m3 = ix >= '2024-01-01'
rows = []
names = list(SIG)
for k in (1, 2, 3):
    for c in itertools.combinations(names, k):
        s = np.logical_and.reduce([SIG[n].values for n in c]); x = ret(pd.Series(s, ix))
        rows.append(dict(rule=' & '.join(c), n=k, is_sh=sh(x[m1]), oos_sh=sh(x[m2]), sh24=sh(x[m3]), inmkt=s[ix >= '2014'].mean()))
core = ['trend20', 'NUPL>sma180', 'DI+>DI-', 'BCI>median', 'price>155d', 'Sharpe1y>0', 'ExSupply falling', 'USDT up']
V = np.vstack([SIG[n].values for n in core]).astype(int)
for k in range(3, 9):
    s = V.sum(0) >= k; x = ret(pd.Series(s, ix)); rows.append(dict(rule=f'vote: >= {k} of 8 core signals', n=99, is_sh=sh(x[m1]), oos_sh=sh(x[m2]), sh24=sh(x[m3]), inmkt=s[ix >= '2014'].mean()))
T = pd.DataFrame(rows); T.to_csv('combo.csv', index=False)
pd.set_option('display.width', 200); pd.set_option('display.max_colwidth', 70)
saved = T[T.rule == 'trend20 & NUPL>sma180 & DI+>DI-'].iloc[0]
print(f"{len(T)} rules tested. Saved rule: IS {saved.is_sh:.2f}  2022+ {saved.oos_sh:.2f}  2024+ {saved.sh24:.2f}")
top = T[T.n < 99].sort_values('is_sh', ascending=False)
print('\nTop 15 by 2014-21 Sharpe (chosen without looking at 2022+):'); print(top.head(15).round(2).to_string(index=False))
print(f"\nRank of the saved rule by 2014-21 Sharpe: {int((top.is_sh > saved.is_sh).sum()) + 1} of {len(top)}")
print(f"Of the top 20 by 2014-21, how many beat the saved rule in 2022+: {(top.head(20).oos_sh > saved.oos_sh).sum()}")
print('\nVotes:'); print(T[T.n == 99].round(2).to_string(index=False))
