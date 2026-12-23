# Sharpe 4 with shorts + leverage: RSI(2) dip-buy on 15 ETFs, each held ETF hedged with an equal short SPY (or rolling beta),
# run as a self-financed overlay on top of the live stack: x = stack + k * (sum h_i*(R_i - b_i*SPY)) - cost - k*gross*0.5%/yr.
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
R = R[~R.index.duplicated()]; r = E.pct_change().dropna(); ix = r.index.intersection(R.index); r, f, Rx = r[ix], rf.reindex(ix).fillna(0), R.reindex(ix).fillna(0)
spy = Rx['SPY']
cap = {}; _run = run
def run(W, R_):  # mr() returns trades; keep its weights
    o = _run(W, R_); cap['W'] = o[1]; return o
def st(x):
    out = []
    for a, b_ in ((None, None), (None, '2023'), ('2024', None)):
        y = x[a:b_]; ex = y - f[y.index]; eq = (1 + y).cumprod()
        out.append(f"{(eq.iloc[-1] ** (252 / len(y)) - 1) * 100:6.2f}/{y.mean() / y.std() * 252 ** .5:5.2f}/{(eq / eq.cummax() - 1).min() * 100:6.2f} ex {ex.mean() / ex.std() * 252 ** .5:5.2f}")
    return " | ".join(out)
beta = pd.DataFrame({a: (Rx[a].rolling(252).cov(spy) / spy.rolling(252).var()).shift().fillna(1) for a in BRD})
print("                      all                              | IS 2020-23                     | OOS 2024+")
print(f"{'stack':20s}", st(r))
for slot in (1 / 15,):
    mr(BRD, R, slot); W = cap['W']; W = W[~W.index.duplicated()].reindex(ix).fillna(0); h = W.shift().fillna(0)
    print("avg invested", round(h.sum(1).mean(), 3))
    turn = W.diff().abs().sum(1).fillna(0)
    for bn, B in (("b=1", 1.0), ("b=roll252", beta)):
        hb = h * B
        o = (h * Rx[BRD]).sum(1) - hb.sum(1) * spy - turn * 2 * COST - h.sum(1) * .005 / 252  # long ETFs + short SPY, borrow 0.5%/yr on gross
        tag = f"slot {'1/15' if slot else '1/n'} {bn}"
        print(f"{tag:20s} overlay alone ann {o.mean()*252*100:5.2f}% Sharpe {o.mean()/o.std()*252**.5:5.2f} corr stack {o.corr(r):5.2f} | IS {o[:'2023'].mean()/o[:'2023'].std()*252**.5:5.2f} OOS {o['2024':].mean()/o['2024':].std()*252**.5:5.2f}")
        for k in (1, 2, 3):
            print(f"{'  stack + %dx' % k:20s}", st(r + k * o))
