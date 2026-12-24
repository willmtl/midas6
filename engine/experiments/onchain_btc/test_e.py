# Futures charts (Binance USD-M archive 2021-12+): sentiment index, market power, OI % change oscillator, long/short ratios.
exec(open('test_c.py').read().split("S = {")[0])
def di(n=14):
    a_ = lambda s: s.ewm(alpha=1/n, adjust=False).mean(); at = a_(tr); return 100 * a_(pdm) / at > 100 * a_(mdm) / at
ADOPT = AND & di(14)
M = pd.read_parquet('bn_metrics.parquet').reindex(idx)
oi = M.sum_open_interest; tkr = M.sum_taker_long_short_vol_ratio; tls = M.sum_toptrader_long_short_ratio; gls = M.count_long_short_ratio
fu7 = fu.rolling(7).sum()
pr = lambda s, n=365: s.rolling(n, min_periods=120).rank(pct=True)
sent = pd.concat([pr(fu7), pr(tkr.rolling(7).mean()), pr(gls), pr(oi.pct_change(30))], axis=1).mean(axis=1)   # 0 = fear, 1 = greed
power = tkr.rolling(30).mean(); oich = oi.pct_change(7)
def latch(on, off):
    s = pd.Series(np.nan, idx); s[on.fillna(False)] = 1; s[off.fillna(False)] = 0; return s.ffill().fillna(0).astype(bool)
S = {
 'Sentiment index > 0.5 (greed side)': (sent > .5, 'state'),
 'Sentiment index < 0.5 (not greedy)': (sent < .5, 'state'),
 'Sentiment zone: buy < 0.2 until > 0.5': (latch(sent < .2, sent > .5), 'zone'),
 'Market power: taker ratio 30d avg > 1': (power > 1, 'state'),
 'Market power 30d change > 0': (power.diff(30) > 0, 'state'),
 'OI 7d change > -15% (no flush)': (oich > -.15, 'state'),
 'OI 7d change < +15% (not overheated)': (oich < .15, 'state'),
 'OI flush zone: buy after 7d OI < -15%, 20d': ((oich < -.15).astype(float).rolling(20, min_periods=1).max() > 0, 'zone'),
 'Top-trader L/S below 90d avg (contrarian)': (tls < tls.rolling(90).mean(), 'state'),
 'All-account L/S below 90d avg (crowd short)': (gls < gls.rolling(90).mean(), 'state'),
}
PER = {'2022-23': ('2022', '2023'), '2024+': ('2024', '2026')}
def strat(sg):
    pos = sg.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001, pos
def sh(x): return x.mean() / x.std() * np.sqrt(365) if len(x) and x.std() > 0 else np.nan
def line(n, sg):
    x, pos = strat(sg); return f"{n:54s} " + '  '.join(f"{sh(x[a_:b]):6.2f}" for a_, b in PER.values()) + f"   in mkt {pos['2022':].mean():.0%}"
print(' ' * 55 + '2022-23   2024+')
print(line('buy-hold', pd.Series(True, idx))); print(line('trend 20d', trend)); print(line('ADOPTED (trend AND NUPL AND DI)', ADOPT))
for n, (s, kind) in S.items():
    s = s.reindex(idx).fillna(False).astype(bool)
    print(line(n + ' | alone', s)); print(line('   on top of adopted (' + ('AND' if kind == 'state' else 'OR') + ')', (ADOPT & s) if kind == 'state' else (ADOPT | s)))
print(f"\nnow: sentiment {sent.dropna().iloc[-1]:.2f}, taker power 30d {power.dropna().iloc[-1]:.3f}, OI 7d {oich.dropna().iloc[-1]:+.1%}")
