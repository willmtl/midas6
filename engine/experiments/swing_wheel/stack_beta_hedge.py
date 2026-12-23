# Sharpe 4 with shorts (not shell shorts) + leverage: hedge the live stack's QQQ beta with short QQQ futures (r - b*(q - rf)),
# then lever back to the stack's vol paying rf + 0.5% on the borrowed part. Leverage keeps Sharpe; only the hedge can lift it.
s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); exec(s[:s.index('m = mr(BRD, R)[0]')])
print("R columns:", list(R.columns)[:20])
q = R['QQQ'] if 'QQQ' in R else R['SPY']
r = E.pct_change().dropna(); ix = r.index.intersection(q.index); r, q, f = r[ix], q[ix].fillna(0), rf.reindex(ix).fillna(0)
def st(x):
    out = []
    for a, b_ in ((None, None), (None, '2023'), ('2024', None)):
        y = x[a:b_]; ex = y - f[y.index]; eq = (1 + y).cumprod()
        out.append(f"{((eq.iloc[-1]) ** (252 / len(y)) - 1) * 100:6.2f}/{y.mean() / y.std() * 252 ** .5:5.2f}/{(eq / eq.cummax() - 1).min() * 100:6.2f} ex {ex.mean() / ex.std() * 252 ** .5:5.2f}")
    return " | ".join(out)
c = r.cov(q) / q.var(); print(f"full-sample beta {c:.2f}, corr {r.corr(q):.2f}")
roll = (r.rolling(63).cov(q) / q.rolling(63).var()).shift().fillna(c)
print("                      all                             | IS 2020-23                     | OOS 2024+")
print(f"{'stack':18s}", st(r))
print(f"{'QQQ':18s}", st(q))
for name, b in (("hedge b=0.25", .25), ("hedge b=0.5", .5), (f"hedge b={c:.2f}", c), ("hedge roll63", roll)):
    h = r - b * (q - f)
    L = r.std() / h.std()
    lev = L * h - (L - 1) * (f + .005 / 252)
    print(f"{name:18s}", st(h)); print(f"{'  lev x%.2f' % L:18s}", st(lev))
# tails: worst / best 5% of stack days, hedge P&L there
lo, hi = r <= r.quantile(.05), r >= r.quantile(.95)
print(f"stack worst-5% days mean {r[lo].mean()*100:.2f}%, hedged(b={c:.2f}) {(r - c*(q-f))[lo].mean()*100:.2f}% | best-5% {r[hi].mean()*100:.2f}% vs {(r - c*(q-f))[hi].mean()*100:.2f}%")
