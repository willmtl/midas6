# STH / LTH realized cap drawdown (realized price drawdown from its running peak; BGeometrics 2022-12+), on top of the saved sleeve.
exec(open("test_f.py").read().split("\nR = {")[0])
sth = bg('sth-realized-price'); lth = bg('lth-realized-price')
dsth = sth / sth.cummax() - 1; dlth = lth / lth.cummax() - 1
R = {'STH realized cap drawdown > -10%': dsth > -.10, 'STH realized cap drawdown < -20% (capitulation, contrarian)': dsth < -.20,
     'STH realized price rising 30d': sth > sth.shift(30), 'LTH realized price rising 30d': lth > lth.shift(30), 'LTH realized cap drawdown > -5%': dlth > -.05}
def strat(sg):
    pos = sg.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001
def sh(x): return x.mean() / x.std() * np.sqrt(365) if x.std() > 0 else np.nan
for per, (a_, b) in {'2023-24': ('2023', '2024'), '2025-26': ('2025', '2026')}.items():
    print(f"\n{per}:  buy-hold {sh(r[a_:b]):5.2f}   saved sleeve {sh(strat(SAVED)[a_:b]):5.2f}")
    for n, g in R.items():
        g = g.reindex(idx).fillna(False).astype(bool)
        print(f"   {n:58s} alone {sh(strat(g)[a_:b]):5.2f}   saved AND this {sh(strat(SAVED & g)[a_:b]):5.2f}")
print(f"\nnow: STH realized cap drawdown {dsth.dropna().iloc[-1]:.1%}, LTH {dlth.dropna().iloc[-1]:.1%}")
