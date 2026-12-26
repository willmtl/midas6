"""Ideas 61-100 of the 100-ideas batch, 2026-12-25: the ones testable from data on disk (+ FRED csvs curl'd from the host).
75 Ichimoku, 76 top-100 new highs minus new lows, 78 Parabolic SAR TQQQ, 79 Aroon, 80 efficiency ratio,
83 cocoa->HSY, 84 eggs->CALM, 85 coffee->SBUX, 86 Cass freight->IYT, 87 ETH/BTC rotation. The rest: blocked, see the verdict.
Sleeves ride on margin over the full stack (borrow T-bill + 1.5%); monthly FRED values are used 45 days after the month."""
import sys, os; sys.path.insert(0, 'engine/experiments/ideas100')
from h import *
def msl(nm, r, on, w):                  # long sleeve on margin over the stack while on (known at the previous close)
    o = lag(on.astype(float)).fillna(0); r = r.reindex(IDX).fillna(0)
    x = (RS + w * o * (r - TB - .015 / 252) - w * o.diff().abs().fillna(0) * .001)
    OUT.append(f'  {nm}: on {o.mean()*100:.0f}% of days'); return row(f'{nm} w{w:g}', x)
def mon(s):                             # monthly FRED value -> usable 45 days after the month starts... after month end
    s = s.copy(); s.index = s.index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=45); return s
ret = lambda t: px(t).pct_change()
head('61-100 technical, breadth, commodity and crypto ideas'); base()
B = px('QQQ', None); H, L, Cq = B.adj_high.astype(float), B.adj_low.astype(float), B.adj_close.astype(float); qr = Cq.pct_change()
row('QQQ alone', qr); OUT.append('  QQQ always-on sleeve controls:')
for w in (.25, .5): msl('QQQ always on', qr, pd.Series(True, IDX), w)

# 75 Ichimoku: close above the cloud and Tenkan > Kijun
tk_ = (H.rolling(9).max() + L.rolling(9).min()) / 2; kj = (H.rolling(26).max() + L.rolling(26).min()) / 2
sa = ((tk_ + kj) / 2).shift(26); sb = ((H.rolling(52).max() + L.rolling(52).min()) / 2).shift(26)
ich = (Cq > np.maximum(sa, sb)) & (tk_ > kj); gates('75 Ichimoku above cloud & Tenkan>Kijun', ich); gates('75 Ichimoku above cloud', Cq > np.maximum(sa, sb))
for w in (.25, .5): msl('75 QQQ sleeve while Ichimoku bullish', qr, ich, w)

# 79 Aroon 25
au = H.rolling(26).apply(lambda x: x.argmax(), raw=True) / 25 * 100; ad = L.rolling(26).apply(lambda x: x.argmin(), raw=True) / 25 * 100
gates('79 Aroon up > Aroon down (25)', au > ad); gates('79 Aroon up > 70', au > 70)
for w in (.25, .5): msl('79 QQQ sleeve while Aroon up > down', qr, au > ad, w)

# 80 Kaufman efficiency ratio (20d): trending -> hold QQQ; choppy -> RSI(2) mean reversion on QQQ
er = (Cq - Cq.shift(20)).abs() / Cq.diff().abs().rolling(20).sum()
tails('80 efficiency ratio 20d', er); gates('80 efficiency ratio > 0.3', er > .3)
dlt = Cq.diff(); rsi = 100 - 100 / (1 + dlt.clip(lower=0).ewm(alpha=.5).mean() / (-dlt.clip(upper=0)).ewm(alpha=.5).mean())
pos = pd.Series(np.nan, Cq.index); pos[rsi < 10] = 1; pos[rsi > 70] = 0; mr = pos.ffill().fillna(0).astype(bool)
sma = Cq > Cq.rolling(100).mean()
for nm, on in (('80 RSI(2) carve-out alone', mr & sma), ('80 trend (ER>0.3 & >100d) alone', (er > .3) & sma),
               ('80 ER allocator: trend if ER>0.3 else RSI(2)', np.where(er > .3, sma, mr & sma))):
    on = pd.Series(on, Cq.index).astype(bool)
    for w in (.25, .5): msl(nm, qr, on, w)

# 78 Parabolic SAR on TQQQ vs SMA200 exit
T = px('TQQQ', None); th, tl, tc = (T[c].astype(float) for c in ('adj_high', 'adj_low', 'adj_close')); tr = tc.pct_change()
def psar(h, l, af0=.02, mx=.2):
    up, af, ep, s = True, af0, h.iloc[0], l.iloc[0]; out = []
    for i in range(len(h)):
        if i:
            s = s + af * (ep - s)
            if up and l.iloc[i] < s: up, s, ep, af = False, ep, l.iloc[i], af0
            elif not up and h.iloc[i] > s: up, s, ep, af = True, ep, h.iloc[i], af0
            elif up and h.iloc[i] > ep: ep, af = h.iloc[i], min(af + af0, mx)
            elif not up and l.iloc[i] < ep: ep, af = l.iloc[i], min(af + af0, mx)
        out.append(up)
    return pd.Series(out, h.index)
ps = psar(th, tl); s200 = Cq > Cq.rolling(200).mean()
row('78 TQQQ alone', tr); row('78 TQQQ while PSAR long, else T-bill', tr.where(lag(ps).reindex(tr.index).fillna(0).astype(bool), 0))
for w in (.1, .2):
    msl('78 TQQQ sleeve while PSAR long', tr, ps, w); msl('78 TQQQ sleeve while QQQ > 200d', tr, s200, w); msl('78 TQQQ sleeve PSAR & >200d', tr, ps & s200, w)

# 76 new highs minus new lows among the top 100 by 20d dollar volume (grouped daily, unadjusted, 252d)
gf = sorted(glob.glob(C + 'grouped/20*.parquet')); gf = [f for f in gf if os.path.basename(f)[:10] >= '2018-12-01']
G = {pd.Timestamp(os.path.basename(f)[:10]): pd.read_parquet(f, columns=['ticker', 'close', 'volume']).set_index('ticker') for f in gf}
G = {d: g for d, g in G.items() if len(g) > 3000}
cl = pd.DataFrame({d: g.close for d, g in G.items()}).T.sort_index(); dv = cl * pd.DataFrame({d: g.volume for d, g in G.items()}).T.sort_index()
del G
dv20 = dv.rolling(20, min_periods=15).mean(); rk = dv20.rank(axis=1, ascending=False) <= 100
nh = (cl >= cl.rolling(252, min_periods=240).max()) & rk; nl = (cl <= cl.rolling(252, min_periods=240).min()) & rk
hl = (nh.sum(axis=1) - nl.sum(axis=1)).rolling(5).mean()
tails('76 top-100 highs minus lows (5d avg)', hl); gates('76 highs minus lows >= 0', hl >= 0); gates('76 highs minus lows > -5', hl > -5)

# 83 / 85 commodity drawdowns -> consumer names; 84 eggs -> CALM; 86 Cass shipments -> IYT
for sid, tk, nm in (('PCOCOUSDM', 'HSY', '83 cocoa'), ('PCOCOUSDM', 'MDLZ', '83 cocoa'), ('PCOFFOTMUSDM', 'SBUX', '85 coffee')):
    f = fred(sid); dd = f / f.rolling(12, min_periods=6).max() - 1; s = mon(dd).reindex(IDX, method='ffill'); r = ret(tk)
    row(f'{tk} alone', r)
    for th_ in (-.2, -.3):
        msl(f'{nm} {th_*100:.0f}% off 12m peak -> {tk}', r, s < th_, .25)
    msl(f'{nm} 3m change < 0 -> {tk}', r, mon(f.pct_change(3)).reindex(IDX, method='ffill') < 0, .25)
e = fred('APU0000708111'); r = ret('CALM'); row('CALM alone', r)
for nm, on in (('84 eggs 3m change > +20% -> CALM', e.pct_change(3) > .2), ('84 eggs 3m change > 0 -> CALM', e.pct_change(3) > 0)):
    msl(nm, r, mon(on.astype(float)).reindex(IDX, method='ffill').fillna(0).astype(bool), .25)
cs = fred('FRGSHPUSM649NCIS'); r = ret('IYT'); row('IYT alone', r); yy = mon(cs.pct_change(12)).reindex(IDX, method='ffill')
tails('86 Cass shipments yoy', yy); msl('86 Cass yoy > 0 -> IYT', r, yy > 0, .25); msl('86 Cass yoy < 0 -> IYT (inverted)', r, yy < 0, .25)
msl('86 Cass 3m change > 0 -> IYT', r, mon(cs.pct_change(3)).reindex(IDX, method='ffill') > 0, .25); gates('86 Cass yoy > 0', yy > 0)

# 87 ETH/BTC 30d ratio momentum (crypto daily closes, stats on stack sessions)
bt = pd.read_parquet(C + 'crypto/kl_spot_BTCUSDT.parquet').c; et = pd.read_parquet(C + 'crypto/kl_spot_ETHUSDT.parquet').c
bt.index, et.index = pd.to_datetime(bt.index), pd.to_datetime(et.index)
rat = (et / bt); m = rat / rat.shift(30) - 1
br, er_ = bt.reindex(IDX, method='ffill').pct_change(), et.reindex(IDX, method='ffill').pct_change()
rot = lag(m > 0).fillna(0).astype(bool); rr = er_.where(rot, br)
row('87 BTC alone', br); row('87 ETH alone', er_); row('87 50/50 BTC/ETH', (br + er_) / 2); row('87 ETH/BTC 30d rotation', rr)
for w in (.1, .2):
    msl('87 BTC sleeve', br, pd.Series(True, IDX), w); msl('87 rotation sleeve', rr, pd.Series(True, IDX), w)
    msl('87 rotation sleeve while BTC > 100d', rr, bt.reindex(IDX, method='ffill') > bt.rolling(100).mean().reindex(IDX, method='ffill'), w)
save('ideas100_61_100', 'Ideas 61-100: technical, breadth, commodity and crypto (testable subset)', 'VERDICT')
