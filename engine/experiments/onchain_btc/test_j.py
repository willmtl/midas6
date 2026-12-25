# Many separate BTC strategies (standalone), plus the leftover chart families as filters on the saved sleeve.
exec(open("test_i.py").read().split("\nR = {")[0])
FR = pd.read_parquet('fred.parquet').reindex(idx).ffill(); Y = pd.read_parquet('yf_macro.parquet').reindex(idx).ffill()
CB = pd.read_parquet('cb_daily.parquet').cl; CB.index = CB.index.normalize(); BK = pd.read_parquet('bn_klines.parquet').close
HR = pd.read_parquet('bn_hourly.parquet'); fund = pd.read_parquet('bn_funding.parquet').funding.reindex(idx)
def strat(sg, cost=.001):
    pos = sg.reindex(idx).fillna(0).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * cost
def sh(x): return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan
def st(x):
    e = (1 + x).cumprod(); return 100 * (e.iloc[-1] ** (365 / max(len(x), 1)) - 1), sh(x), 100 * (e / e.cummax() - 1).min()
# ---------- session / calendar strategies from hourly data ----------
hr = HR.c.pct_change().fillna(0); hh = hr.index.hour
def sess(mask, cost=.001):
    pos = pd.Series(mask.astype(float), hr.index); x = pos.shift(1).fillna(0) * hr - pos.diff().abs().fillna(0) * cost
    return (1 + x).groupby(x.index.normalize()).prod() - 1
SESS = {'US hours only (13-21 UTC)': sess((hh >= 13) & (hh < 21)), 'Asia hours only (0-8 UTC)': sess(hh < 8), 'Europe hours (8-13 UTC)': sess((hh >= 8) & (hh < 13)),
        'overnight US (21-13 UTC)': sess((hh >= 21) | (hh < 13))}
# ---------- standalone strategies (daily) ----------
fg_ = FG; liq = (FR.WALCL - FR.WTREGEN - FR.RRPONTSYD.fillna(0))
cbp = (CB.reindex(idx) / BK.reindex(idx) - 1)
dow = pd.Series(idx.dayofweek, idx); dom = pd.Series(idx.day, idx); dim = pd.Series(idx.days_in_month, idx)
dc_on = p >= p.rolling(55).max().shift(1); dc_off = p <= p.rolling(20).min().shift(1)
donch = pd.Series(np.nan, idx); donch[dc_on] = 1; donch[dc_off] = 0; donch = donch.ffill().fillna(0)
nupl_dca = pd.Series(0.0, idx); cur = 0.0
for i, t in enumerate(idx):
    nu = NUPL.reindex(idx).iloc[i]
    if nu > .6: cur = 0.0
    elif nu < 0 and t.dayofweek == 0: cur = min(1.0, cur + 1 / 52)
    nupl_dca.iloc[i] = cur
carry = (fund.rolling(7).mean() > 0).astype(float); carry_x = (carry.shift(1).fillna(0) * fund.fillna(0) - carry.diff().abs().fillna(0) * .002)   # long spot + short perp: earns funding, price-neutral
S = {
 'SAVED SLEEVE (trend+NUPL+DI+crowd)': strat(SAVED), 'buy and hold': r,
 'Donchian 55/20 breakout (turtle)': strat(donch), '12-month momentum (p > p 365d ago)': strat(p > p.shift(365)), '20d trend alone': strat(trend),
 'Ichimoku above cloud': strat(p > np.maximum(spanA, spanB)), 'MACD > signal': strat(macd > ema(macd, 9)), 'RSI14 > 50': strat(rsi14 > 50),
 'halving window 0-550d': strat(since <= 550), 'capitulation DCA (NUPL<0 buy weekly, sell NUPL>0.6)': (nupl_dca.shift(1).fillna(0) * r),
 'weekdays only (Mon-Fri)': strat(dow < 5), 'weekends only': strat(dow >= 5), 'turn of month (last 3 + first 3 days)': strat((dom <= 3) | (dom > dim - 3)),
 'Coinbase premium > 0 (7d avg)': strat(cbp.rolling(7).mean() > 0), 'Fed net liquidity rising 4w': strat(liq > liq.shift(28)),
 'DXY below its 50d MA': strat(FR.DTWEXBGS < FR.DTWEXBGS.rolling(50).mean()), 'VIX < 20': strat(FR.VIXCLS < 20),
 'gold-ratio: BTC/gold > its 200d MA': strat((p / Y['GC=F']) > (p / Y['GC=F']).rolling(200).mean()),
 'QQQ > 200d (risk-on gate alone)': strat(Y.QQQ > Y.QQQ.rolling(200).mean()),
 'funding carry (spot long + perp short when funding > 0)': carry_x.fillna(0),
 'hashrate: 30d > 60d MA (hash ribbon recovery)': strat(B.HashRate.reindex(idx).rolling(30).mean() > B.HashRate.reindex(idx).rolling(60).mean()),
 'new 365d high in last 30d (yearly-high breakout)': strat((p >= p.rolling(365).max()).astype(float).rolling(30).max() > 0),
 'days since ATH < 180': strat((p >= p.cummax()).astype(float).rolling(180).max() > 0),
 'choppiness index < 50 (trending) AND trend': strat(trend & ((np.log10((tr.rolling(14).sum()) / (p.rolling(14).max() - p.rolling(14).min())) / np.log10(14) * 100) < 50)),
}
for k, v in SESS.items(): S[k] = v.reindex(idx).fillna(0)
PER = {'2014-17': ('2014', '2017'), '2018-21': ('2018', '2021'), '2022-23': ('2022', '2023'), '2024+': ('2024', '2026')}
base = strat(SAVED)
print(f"{'strategy':56s}" + ''.join(f"{k:>18s}" for k in PER) + "   corr w/ saved (2018+)")
rows = []
for n, x in S.items():
    x = x.reindex(idx).fillna(0); cells = []
    for a, b in PER.values():
        xx = x[a:b]; cells.append(st(xx) if xx.abs().sum() > 0 else (np.nan, np.nan, np.nan))
    c = x['2018':].corr(base['2018':]); rows.append(dict(name=n, **{f"sh_{k}": c_[1] for k, c_ in zip(PER, cells)}, corr=c))
    print(f"{n:56s}" + ''.join('{:6.0f}%/{:4.2f}/{:4.0f}%'.format(*c_) if not np.isnan(c_[1]) else f"{'n/a':>18s}" for c_ in cells) + f"   {c:5.2f}")
print("cells: CAGR / Sharpe / max DD (100% of a BTC budget, 10 bp per switch)")
pd.DataFrame(rows).to_csv('strategies.csv', index=False)
pd.DataFrame({k: v.reindex(idx).fillna(0) for k, v in S.items()}).to_parquet('strat_rets.parquet')
print(f"\nnow: Coinbase premium 7d {cbp.rolling(7).mean().dropna().iloc[-1]:+.3%}, Fed net liquidity 4w {liq.dropna().iloc[-1] / liq.dropna().iloc[-29] - 1:+.1%}, DXY vs 50d {FR.DTWEXBGS.dropna().iloc[-1] / FR.DTWEXBGS.rolling(50).mean().dropna().iloc[-1] - 1:+.1%}, VIX {FR.VIXCLS.dropna().iloc[-1]:.1f}, funding 7d {fund.rolling(7).mean().dropna().iloc[-1]:+.4%}/day")
