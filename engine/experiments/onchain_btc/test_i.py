# New charts from bitbo / lookintobitcoin / bgeometrics / coinglass / newhedge, rebuilt from free data, vs the saved BTC sleeve.
exec(open("test_f.py").read().split("\nR = {")[0])
X = pd.read_parquet('cm_extra.parquet').reindex(idx); FG = pd.read_parquet('fng.parquet').fng.reindex(idx)
p = P.reindex(idx); mc = B.CapMrktCurUSD.reindex(idx); rc = mc / B.CapMVRVCur.reindex(idx); rp = rc / B.SplyCur.reindex(idx)
ma = lambda n: p.rolling(n, min_periods=n).mean()
days = (idx - pd.Timestamp('2009-01-03')).days.values; plaw = pd.Series(10 ** -17.01 * days.astype(float) ** 5.82, idx)
mvz = (mc - rc) / mc.expanding(365).std(); mvz2 = (mc - rc) / mc.rolling(730).std()
miner = (B.IssTotUSD.reindex(idx).fillna(0) + B.FeeTotNtv.reindex(idx).fillna(0) * p).cumsum(); thermo = mc / miner
avgcap = mc.expanding().mean(); delta = rc - avgcap
ema = lambda s, n: s.ewm(span=n, adjust=False).mean(); macd = ema(p, 12) - ema(p, 26)
d_ = p.diff(); rsi14 = 100 - 100 / (1 + d_.clip(lower=0).ewm(alpha=1/14).mean() / (-d_).clip(lower=0).ewm(alpha=1/14).mean())
hi9, lo9 = p.rolling(9).max(), p.rolling(9).min(); hi26, lo26 = p.rolling(26).max(), p.rolling(26).min(); hi52, lo52 = p.rolling(52).max(), p.rolling(52).min()
spanA = (((hi9 + lo9) / 2 + (hi26 + lo26) / 2) / 2).shift(26); spanB = ((hi52 + lo52) / 2).shift(26)
halv = pd.to_datetime(['2012-11-28', '2016-07-09', '2020-05-11', '2024-04-20']); since = pd.Series([(t - halv[halv <= t].max()).days if (halv <= t).any() else 9999 for t in idx], idx)
aa = X.AdrActCnt; nadr = X.AdrBalCnt
R = {
 'price > 200-week MA': p > ma(1400), 'Mayer multiple (p/200d) between 1 and 2.4': (p / ma(200) > 1) & (p / ma(200) < 2.4), 'Mayer multiple < 1 (contrarian)': p / ma(200) < 1,
 '50d > 200d (golden cross)': ma(50) > ma(200), 'Pi cycle top not hit (111d < 2 x 350d)': ma(111) < 2 * ma(350),
 'investor tool: price < 5 x 2-yr MA': p < 5 * ma(730), 'golden ratio: price < 1.6 x 350d MA': p < 1.6 * ma(350),
 'power law: price < 2 x fair value': p < 2 * plaw, 'power law: price < fair value (cheap)': p < plaw,
 'MVRV Z-score < 6': mvz < 6, 'MVRV Z 2y rolling < 3': mvz2 < 3, 'thermocap multiple < 20': thermo < 20,
 'delta: market cap > delta cap (above floor)': mc > delta, 'realized price rising 30d': rp > rp.shift(30),
 'daily RSI(14) > 50': rsi14 > 50, 'MACD > signal': macd > ema(macd, 9), 'Ichimoku: price above cloud': p > np.maximum(spanA, spanB),
 'halving window: 0-500 days after halving': since <= 500, 'halving window: 0-550 days after halving': since <= 550,
 'Fear & Greed < 75 (no extreme greed)': FG < 75, 'Fear & Greed > its 100d MA': FG > FG.rolling(100).mean(), 'Fear & Greed < 25 (extreme fear, contrarian)': FG < 25,
 'active addresses 30d > 365d avg': aa.rolling(30).mean() > aa.rolling(365).mean(),
 'active address sentiment: price 28d chg < AA 28d chg + 1 sd': (p.pct_change(28) - aa.rolling(7).mean().pct_change(28)) < (p.pct_change(28) - aa.rolling(7).mean().pct_change(28)).rolling(365).std(),
 'non-zero addresses rising 30d': nadr > nadr.shift(30),
}
def strat(sg):
    pos = sg.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001
def sh(x): return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan
PER = {'2014-19': ('2014', '2019'), '2020-23': ('2020', '2023'), '2024+': ('2024', '2026')}
base = [sh(strat(SAVED)[a:b]) for a, b in PER.values()]
print(f"{'':58s}  alone: 2014-19 2020-23 2024+ | saved AND this: 2014-19 2020-23 2024+")
print(f"{'saved sleeve':58s}  {'':23s}| {base[0]:6.2f} {base[1]:7.2f} {base[2]:6.2f}")
rows = []
for n, g in R.items():
    g = g.reindex(idx).fillna(False).astype(bool); al = [sh(strat(g)[a:b]) for a, b in PER.values()]; on = [sh(strat(SAVED & g)[a:b]) for a, b in PER.values()]
    beat = sum(o > b_ + .02 for o, b_ in zip(on, base) if not np.isnan(o)); rows.append((n, al, on, beat))
    print(f"{n:58s}  {al[0]:6.2f} {al[1]:7.2f} {al[2]:6.2f} | {on[0]:6.2f} {on[1]:7.2f} {on[2]:6.2f}  {'<-- beats in all 3' if beat == 3 else ''}")
print(f"\nnow: Mayer {(p / ma(200)).dropna().iloc[-1]:.2f}, 200w MA ${ma(1400).dropna().iloc[-1]:,.0f}, power-law fair ${plaw.iloc[-1]:,.0f}, MVRV Z {mvz.dropna().iloc[-1]:.2f}, F&G {FG.dropna().iloc[-1]:.0f}, days since halving {since.iloc[-1]}")
