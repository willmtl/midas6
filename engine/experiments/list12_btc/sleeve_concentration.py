# Idea 99: do the adopted BTC sleeves still add to the live stack without their biggest episode / best year?
# Stack: live variant (stack_iter_check "A+3D take 4x, wait"), daily equity 2020-03 -> 2026-12.
# Main sleeve 15%: BTC close > close 20d ago AND NUPL (1 - 1/MVRV, Coin Metrics) > its 180d SMA AND +DI(14) > -DI(14),
#   only while QQQ > 200d SMA; prior-close signals, 10 bp a side. (Binance L/S filter and the x1.5 boost left out.)
# OI-reset sleeve 5%: Bybit OI <= 30d ago and >= 10% under its 30d max, then 7 days within a 5% range, buy, hold 20d.
# Blend = stack x0.8 + 0.15 main + 0.05 reset (rest of capital assumed in the stack). Drop = sleeve set to cash on those days.
import numpy as np, pandas as pd
E = pd.read_csv('stack_iter_check.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
Y = pd.read_parquet('yf.parquet'); b = Y['BTC-USD'].dropna(); q = Y['QQQ'].Close.dropna()
B = pd.read_parquet('cm_btc.parquet'); B.index = pd.to_datetime(B.index).tz_localize(None)
nupl = (1 - 1 / B.CapMVRVCur).reindex(b.index).ffill()
up, dn = b.High.diff(), -b.Low.diff()
tr = pd.concat([b.High - b.Low, (b.High - b.Close.shift()).abs(), (b.Low - b.Close.shift()).abs()], axis=1).max(axis=1)
pdi = pd.Series(np.where((up > dn) & (up > 0), up, 0), b.index).ewm(alpha=1 / 14).mean() / tr.ewm(alpha=1 / 14).mean()
mdi = pd.Series(np.where((dn > up) & (dn > 0), dn, 0), b.index).ewm(alpha=1 / 14).mean() / tr.ewm(alpha=1 / 14).mean()
qok = (q > q.rolling(200).mean()).reindex(b.index).ffill().fillna(False)
sig = (b.Close > b.Close.shift(20)) & (nupl > nupl.rolling(180).mean()) & (pdi > mdi) & qok
ret = b.Close.pct_change().fillna(0)
pos_m = sig.shift(1).fillna(False).astype(float)
D = pd.read_parquet('bybit_btc_oi.parquet'); D = D[~D.index.duplicated()]; D.index = pd.to_datetime(D.index).tz_localize(None).normalize()
oi = D.oi.values; mx = D.oi.rolling(30).max().values; pr = np.zeros(len(D)); armed = -1
for t in range(30, len(D)):
    if oi[t] <= oi[t - 30] and oi[t] <= .9 * mx[t]: armed = t
    w = oi[t - 6:t + 1]
    if armed >= 0 and t - armed <= 30 and w.max() / w.min() - 1 <= .05 and pr[t] == 0:
        pr[t + 1:t + 21] = 1; armed = -1
pos_r = pd.Series(pr, D.index).reindex(b.index).fillna(0)

def episodes(pos):   # contiguous holding spells -> (start, end)
    s = pos.diff().fillna(pos.iloc[0]); st, en = pos.index[s > 0], pos.index[s < 0]
    en = list(en) + [pos.index[-1]] * (len(st) - len(en)); return list(zip(st, en))

def sleeve_ret(pos):
    return ret * pos - .001 * pos.diff().abs().fillna(0)

def to_stack(r):   # compound BTC calendar-day returns onto stack trading days
    e = (1 + r).cumprod().reindex(E.index.union(r.index)).ffill().reindex(E.index); return e.pct_change().fillna(0)

se = E.pct_change().fillna(0)
def stats(r, lab):
    e = (1 + r).cumprod(); y = len(r) / 252; out = []
    for n, m in (('IS 2020-23', r.index < '2024'), ('OOS 2024+', r.index >= '2024'), ('all', r.index == r.index)):
        x = r[m]; ex = (1 + x).cumprod()
        out.append(f"{n} {(ex.iloc[-1] ** (252 / len(x)) - 1) * 100:5.1f}%/{x.mean() / x.std() * 252 ** .5:4.2f}/{(ex / ex.cummax() - 1).min() * 100:5.1f}%")
    print(f"  {lab:46s} " + ' | '.join(out))

base = se; print('CAGR / Sharpe / maxDD'); stats(base, 'stack alone')
for name, pos, w in (('main 15%', pos_m, .15), ('OI reset 5%', pos_r, .05)):
    eps = episodes(pos[pos.index >= E.index[0]]); r = sleeve_ret(pos)
    contrib = pd.Series({(s, e): (1 + r.loc[s:e]).prod() - 1 for s, e in eps}).sort_values(ascending=False)
    yr = (1 + r[r.index >= E.index[0]]).groupby(r[r.index >= E.index[0]].index.year).prod() - 1
    print(f"\n{name}: {len(eps)} episodes in the stack window; top 5 episodes " + ', '.join(f"{s.date()} {v*100:+.0f}%" for (s, e), v in contrib.head(5).items())
          + f"; share of summed episode returns from the top 1 / 3: {contrib.iloc[0] / contrib.sum() * 100:.0f}% / {contrib.head(3).sum() / contrib.sum() * 100:.0f}%")
    print('  by year: ' + ' '.join(f"{k}:{v*100:+.0f}%" for k, v in yr.items()))
    def blend(pp): return (1 - w) * se + w * to_stack(sleeve_ret(pp))
    stats(blend(pos), f'stack + {name}')
    for k in (1, 3):
        pp = pos.copy()
        for s, e in contrib.index[:k]: pp.loc[s:e] = 0
        stats(blend(pp), f'stack + {name}, without top {k} episode(s)')
    oos = contrib[[s >= pd.Timestamp('2024-01-01') for s, e in contrib.index]]   # overall top episodes may all be IS
    for k in (1, 3):
        pp = pos.copy()
        for s, e in oos.index[:k]: pp.loc[s:e] = 0
        stats(blend(pp), f'stack + {name}, without top {k} OOS episode(s)')
    for best in yr.nlargest(1).index:
        pp = pos.copy(); pp[pp.index.year == best] = 0; stats(blend(pp), f'stack + {name}, without best year {best}')
    stats((1 - w) * se, f'stack x{1-w:.2f} + cash')
