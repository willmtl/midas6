# Dashboard 669fdb8d0a078b098fffce8c: ADX, Garman-Klass vol, drawdown zones, futures-power proxy. Alone and on top of trend AND NUPL>SMA180.
exec(open('test_a.py').read().split("PER = {")[0])
import yfinance as yf
O = yf.download('BTC-USD', start='2014-01-01', progress=False, auto_adjust=False)
O.columns = O.columns.get_level_values(0); O.index = O.index.tz_localize(None).normalize(); O = O.reindex(idx)
H, L, C, Op = O.High, O.Low, O.Close, O.Open
def latch(on, off):
    s = pd.Series(np.nan, idx); s[on.reindex(idx).fillna(False)] = 1; s[off.reindex(idx).fillna(False)] = 0; return s.ffill().fillna(0).astype(bool)
# ADX(14), Wilder
up, dn = H.diff(), -L.diff(); pdm = up.where((up > dn) & (up > 0), 0.); mdm = dn.where((dn > up) & (dn > 0), 0.)
tr = pd.concat([H - L, (H - C.shift()).abs(), (L - C.shift()).abs()], axis=1).max(axis=1)
a = lambda s: s.ewm(alpha=1/14, adjust=False).mean(); atr = a(tr); pdi = 100 * a(pdm) / atr; mdi = 100 * a(mdm) / atr
adx = a(100 * (pdi - mdi).abs() / (pdi + mdi)); sig = adx.ewm(span=9).mean()
gk = np.sqrt((0.5 * np.log(H / L) ** 2 - (2 * np.log(2) - 1) * np.log(C / Op) ** 2).rolling(30).mean() * 365)
dd = P / P.cummax() - 1
tk = (K.taker_buy / K.vol).reindex(idx); tkp = tk.rolling(30).mean()
nsma = NUPL > NUPL.rolling(180).mean(); AND = trend & nsma
S = {
 'ADX > 25 and +DI > -DI (strong uptrend)': ((adx > 25) & (pdi > mdi), 'state'),
 '+DI > -DI': (pdi > mdi, 'state'),
 'ADX > signal and +DI > -DI': ((adx > sig) & (pdi > mdi), 'state'),
 'ADX < 20 (no trend, chart "calm")': (adx < 20, 'state'),
 'Garman-Klass vol 30d < 1y median': (gk < gk.rolling(365).median(), 'state'),
 'Garman-Klass vol < 1y median and trend': ((gk < gk.rolling(365).median()), 'state'),
 'Drawdown from ATH > -20% (near highs)': (dd > -.2, 'state'),
 'Drawdown zone: buy < -60%, sell > -20%': (latch(dd < -.6, dd > -.2), 'zone'),
 'Drawdown zone: buy < -50%, sell > -30%': (latch(dd < -.5, dd > -.3), 'zone'),
 'Futures-power proxy: taker 30d avg rising vs 30d ago': (tkp > tkp.shift(30), 'state'),
}
PER = {'2014-19': ('2014', '2019'), '2020-23': ('2020', '2023'), '2024+': ('2024', '2026')}
def strat(sg):
    pos = sg.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001, pos
def sh(x): return x.mean() / x.std() * np.sqrt(365) if len(x) and x.std() > 0 else np.nan
def line(n, sg):
    x, pos = strat(sg); return f"{n:58s} " + '  '.join(f"{sh(x[a_:b]):5.2f}" for a_, b in PER.values()) + f"   in mkt {pos['2014':].mean():.0%}"
print(' ' * 59 + '2014-19 2020-23  2024+')
print(line('buy-hold', pd.Series(True, idx))); print(line('trend 20d', trend)); print(line('ADOPTED: trend AND NUPL>SMA180', AND))
for n, (s, kind) in S.items():
    s = s.reindex(idx).fillna(False).astype(bool)
    print(line(n + ' | alone', s))
    print(line('   on top of adopted (' + ('AND' if kind == 'state' else 'OR') + ')', (AND & s) if kind == 'state' else (AND | s)))
