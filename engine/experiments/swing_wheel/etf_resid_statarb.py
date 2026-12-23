# Sharpe 4 search, untested idea #2 (Avellaneda-Lee style): 14 sector/index ETFs, residual vs SPY (rolling 60d beta),
# cross-sectional reversal of the last L days' residual, gross 1, SPY-beta-neutral (P&L = weights . next-day residual), 5bp/side.
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
R = R[~R.index.duplicated()].fillna(0)
r = E.pct_change().dropna(); f = rf.reindex(R.index).fillna(0)
def st(x):
    out = []
    for a, b_ in ((None, None), (None, '2023'), ('2024', None)):
        y = x[a:b_]; ex = y - f.reindex(y.index).fillna(0); eq = (1 + y).cumprod()
        out.append(f"{((eq.iloc[-1]) ** (252 / len(y)) - 1) * 100:6.2f}/{y.mean() / y.std() * 252 ** .5:5.2f}/{(eq / eq.cummax() - 1).min() * 100:6.2f} ex {ex.mean() / ex.std() * 252 ** .5:5.2f}")
    return " | ".join(out)
m = R['SPY']; X = R.drop(columns='SPY')
beta = (X.rolling(60).cov(m).div(m.rolling(60).var(), axis=0)).shift()
res = (X - beta.mul(m, axis=0)).dropna(how='all')
print("                      all                             | IS 2020-23                     | OOS 2024+")
for L in (1, 3, 5, 10):
    z = res.rolling(L).sum(); z = z.sub(z.mean(1), axis=0)
    w = (-z).div(z.abs().sum(1), axis=0).fillna(0)            # gross 1, dollar-neutral
    pnl = (w.shift() * res).sum(1) - COST * w.diff().abs().sum(1)
    pnl = pnl['2006':] if len(pnl['2006':]) else pnl
    ix = r.index.intersection(pnl.index); p = pnl[ix]
    print(f"L={L:<2d} alone {'':7s}", st(pnl), f"| on stack dates corr {r[ix].corr(p):.2f}")
    for k in (1, 2, 4):
        print(f"L={L:<2d} stack+{k}x   ", st(r[ix] + k * (p - f[ix] * 0)))
print(f"{'stack':18s}", st(r))
# gross vs cost split: is the loss the signal or the 5bp/side turnover? Momentum = sign flip of the gross.
for L in (1, 3, 5, 10, 21):
    z = res.rolling(L).sum(); z = z.sub(z.mean(1), axis=0); w = (-z).div(z.abs().sum(1), axis=0).fillna(0)
    g = (w.shift() * res).sum(1)['2006':]; c = (COST * w.diff().abs().sum(1))['2006':]
    sh = lambda x: x.mean() / x.std() * 252 ** .5
    print(f"L={L:<2d} reversal gross Sharpe {sh(g):5.2f} (IS {sh(g[:'2023']):5.2f} OOS {sh(g['2024':]):5.2f}), cost {c.mean()*252*100:5.1f}%/yr; momentum net {sh(-g - c):5.2f} (IS {sh((-g-c)[:'2023']):5.2f} OOS {sh((-g-c)['2024':]):5.2f})")
