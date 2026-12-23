# Deeper uses of the dashboard charts on top of the adopted sleeve (trend AND NUPL>SMA180 AND +DI>-DI):
# top exits (overheated zones), early-cycle sizing, STH cost-basis proxy (155d VWAP) with full history.
exec(open('test_c.py').read().split("S = {")[0])
def di(n=14):
    a_ = lambda s: s.ewm(alpha=1/n, adjust=False).mean(); at = a_(tr); return 100 * a_(pdm) / at > 100 * a_(mdm) / at
ADOPT = AND & di(14)
mvz = (B.CapMrktCurUSD - B.CapMrktCurUSD / B.CapMVRVCur).reindex(idx) / B.CapMrktCurUSD.reindex(idx).expanding(365).std()   # MVRV z (expanding std: no look-ahead)
vol = K.vol.reindex(idx) * P   # Binance USD volume, 2017+
vw = lambda n: (P * vol).rolling(n, min_periods=int(n*.8)).sum() / vol.rolling(n, min_periods=int(n*.8)).sum()
sth = vw(155); sth_px = P.rolling(155).mean()   # volume-weighted (2017+) and plain (2014+) 155d cost proxies
PER = {'2014-19': ('2014', '2019'), '2020-23': ('2020', '2023'), '2024+': ('2024', '2026')}
def strat(w):   # w = position size 0..2
    pos = w.reindex(idx).fillna(0).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001, pos
def sh(x): return x.mean() / x.std() * np.sqrt(365) if len(x) and x.std() > 0 else np.nan
def cg(x): e = (1 + x).cumprod(); return (e.iloc[-1] ** (365 / len(x)) - 1) * 100
def line(n, w):
    x, pos = strat(w); return f"{n:56s} " + '  '.join(f"{sh(x[a_:b]):5.2f}" for a_, b in PER.values()) + "   CAGR " + ' '.join(f"{cg(x[a_:b]):5.0f}" for a_, b in PER.values()) + f"   avg size {pos['2014':].mean():.2f}"
A = ADOPT.astype(float)
print(' ' * 57 + '2014-19 2020-23 2024+        CAGR by period')
print(line('ADOPTED (trend AND NUPL AND DI)', A))
print('-- 1. exit in overheated zones')
for n, hot in {'NUPL > 0.6': NUPL > .6, 'NUPL > 0.7': NUPL > .7, 'MVRV > 3': MV > 3, 'MVRV z > 5': mvz > 5, 'Puell > 2.5': puell > 2.5, 'Puell > 3.5': puell > 3.5,
               'price > 2x 155d avg': P > 2 * sth_px}.items():
    print(line(f'   adopted, flat while {n} (in zone {hot["2014":].mean():.0%})', A * (~hot.fillna(False))))
print('-- 2. size up early in the cycle (x1.5 / x2 when sleeve on and NUPL low)')
for lo in (.25, .4):
    for k in (1.5, 2):
        print(line(f'   x{k} while NUPL < {lo}', A * np.where(NUPL < lo, k, 1)))
print('-- 3. short-term-holder cost proxy')
print(line('   price > 155d avg (2014+) alone', (P > sth_px).astype(float)))
print(line('   adopted AND price > 155d avg', A * (P > sth_px)))
print(line('   price > 155d VWAP (2017+) alone', (P > sth).astype(float)))
print(line('   adopted AND price > 155d VWAP', A * (P > sth).where(sth.notna(), True)))
print(line('   adopted, x1.5 when price < 1.2x 155d avg (near cost)', A * np.where(P < 1.2 * sth_px, 1.5, 1)))
