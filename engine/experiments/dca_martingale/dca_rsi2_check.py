exec(open('dca_etf.py').read().split("V = {")[0])
def xs(x): e = x - tb.reindex(x.index).fillna(0); return e.mean() / e.std() * np.sqrt(252)
V = {'plain 1/15': (lambda c, e, r: False, 1/15, 0), 'plain 1/30 (half)': (lambda c, e, r: False, 1/30, 0)}
for st in (.02, .03, .05): V[f'1/30 + 1/30 at -{st:.0%}'] = (lambda c, e, r, st=st: c <= e * (1 - st), 1/30, 1/30)
V['1/30 + 1/30 if RSI2 < 5 again'] = (lambda c, e, r: r < 5, 1/30, 1/30)
V['1/45 + 2/45 at -3% (martingale, same max)'] = (lambda c, e, r: c <= e * .97, 1/45, 2/45)
print('                                          excess-Sharpe all / 1999-2012 / 2013+   P&L per $ of avg invested/yr   maxDD')
for n, v in V.items():
    W = rsi2(*v); x = port(W, R); ex_ = x - tb.reindex(x.index).fillna(0)
    print(f"  {n:42s} {xs(x):5.2f} / {xs(x[:'2012']):5.2f} / {xs(x['2013':]):5.2f}        {ex_.mean() * 252 / W.sum(1).mean():6.1%}              {met(x)[2]:6.1f}")
