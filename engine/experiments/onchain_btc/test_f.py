# STH SOPR multiple 30DMA/365DMA and supply in profit (BGeometrics, 2022-12+), on top of the saved sleeve.
exec(open('test_e.py').read().split("PER = {")[0])
import json
def bg(name):
    d = json.load(open(f'bg_{name}.json')); k = [c for c in d[0] if c not in ('d', 'unixTs')][0]
    return pd.Series({pd.Timestamp(x['d']): float(x[k]) for x in d if x[k] is not None}).reindex(idx)
s = bg('sth-sopr'); sp = bg('supply-profit')
mult = s.rolling(30).mean() / s.rolling(365, min_periods=300).mean()
cr = (gls < gls.rolling(90).mean()).reindex(idx); crowd = cr.where(idx >= pd.Timestamp('2022-03-01'), True).fillna(False).astype(bool)
SAVED = ADOPT & crowd
spn = sp / sp.rolling(365, min_periods=300).max() if sp.max() > 1.5 else sp
R = {'STH SOPR multiple > 1 (STH selling in profit)': mult > 1, 'STH SOPR multiple < 1 (STH selling at loss, contrarian)': mult < 1,
     'STH SOPR multiple rising 7d': mult > mult.shift(7), 'Supply in profit > its 90d avg': sp > sp.rolling(90).mean(),
     'Supply in profit < its 90d avg (contrarian)': sp < sp.rolling(90).mean()}
def strat(sg):
    pos = sg.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001
def sh(x): return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan
print(f"data: STH SOPR multiple from {mult.first_valid_index().date()}, supply in profit from {sp.first_valid_index().date()}")
for per, (a_, b) in {'2024': ('2024', '2024'), '2025-26': ('2025', '2026'), '2024+': ('2024', '2026')}.items():
    print(f"\n{per}:  buy-hold {sh(r[a_:b]):5.2f}   saved sleeve {sh(strat(SAVED)[a_:b]):5.2f}")
    for n, g in R.items():
        g = g.reindex(idx).fillna(False).astype(bool)
        print(f"   {n:56s} alone {sh(strat(g)[a_:b]):5.2f}   saved AND this {sh(strat(SAVED & g)[a_:b]):5.2f}")
print(f"\nnow: STH SOPR multiple {mult.dropna().iloc[-1]:.3f}, supply in profit {sp.dropna().iloc[-1]:.3g}")
