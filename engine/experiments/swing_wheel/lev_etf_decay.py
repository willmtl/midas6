# Sharpe 4 with non-shell shorts + leverage: short TQQQ and SQQQ, equal notional g/2 each, reset every N sessions (the decay
# shows only between resets; a daily reset earns just the expense ratios). Short proceeds earn bills; borrow TQQQ 1%/yr, SQQQ 4%/yr,
# 5 bp a side on each reset. Overlay on the live stack: x = stack + pair P&L.
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
r = E.pct_change().dropna(); T = pd.DataFrame({t: tr(t) for t in ('TQQQ', 'SQQQ')}); T = T[~T.index.duplicated()]
ix = r.index.intersection(T.dropna().index); r, f, T = r[ix], rf.reindex(ix).fillna(0), T.reindex(ix).fillna(0)
def st(x):
    out = []
    for a, b_ in ((None, None), (None, '2023'), ('2024', None)):
        y = x[a:b_]; ex = y - f[y.index]; eq = (1 + y).cumprod()
        out.append(f"{(eq.iloc[-1] ** (252 / len(y)) - 1) * 100:6.2f}/{y.mean() / y.std() * 252 ** .5:5.2f}/{(eq / eq.cummax() - 1).min() * 100:6.2f} ex {ex.mean() / ex.std() * 252 ** .5:5.2f}")
    return " | ".join(out)
def pair(N, g):  # daily P&L as a fraction of capital; capital fixed (no compounding within the pair), reset every N sessions
    out, nT, nS = [], g / 2, g / 2
    for i, d in enumerate(ix):
        reset = i % N == 0
        pnl = -(nT * T.TQQQ[d] + nS * T.SQQQ[d]) - (nT * .01 + nS * .04) / 252
        nT, nS = nT * (1 + T.TQQQ[d]), nS * (1 + T.SQQQ[d])
        if reset: pnl -= 2 * 5e-4 * (abs(nT - g / 2) + abs(nS - g / 2)) + (0 if i else 5e-4 * g); nT = nS = g / 2
        out.append(pnl)
    return pd.Series(out, ix)
print("                      all                              | IS 2020-23                     | OOS 2024+")
print(f"{'stack':20s}", st(r))
for N in (5, 21, 63):
    p = pair(N, 1.0)
    lo = r <= r.quantile(.05)
    print(f"pair N={N:<3d} alone ann {p.mean()*252*100:6.2f}% Sharpe {p.mean()/p.std()*252**.5:5.2f} (IS {p[:'2023'].mean()/p[:'2023'].std()*252**.5:5.2f} OOS {p['2024':].mean()/p['2024':].std()*252**.5:5.2f}) worst day {p.min()*100:.2f}% corr stack {p.corr(r):5.2f}, on stack worst-5% days {p[lo].mean()*100:.2f}%")
    for g in (.5, 1, 2):
        print(f"{'  stack + %.1fx' % g:20s}", st(r + g * p))
