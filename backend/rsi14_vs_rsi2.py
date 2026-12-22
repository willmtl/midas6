"""Is RSI(2) < 5 the same signal as RSI(14) < 25? Overlap of first-day signals inside QQQ weak spells (same stock, within
+-3 sessions), then the scanner (weak_combo.py all 68, 5 slots, idle in SPY) on each trigger with the 50d-average
target clipped 10-30% and fixed +15%. 1999+, no costs, same 68 survivors.
Run: deck-stack exec backend -- python rsi14_vs_rsi2.py
"""
exec(open("weak_combo.py").read().split("spy = pd.Series(spy_c, ix)")[0])
C = pd.DataFrame({t: D[t].Close for t in ST})
ma50, col = (C.rolling(50).mean() / C - 1).values, {t: j for j, t in enumerate(ST)}
t50 = lambda t, i: float(np.clip(np.nan_to_num(ma50[i, col[t]], nan=.15), .1, .3))
B = {k: build(k) for k in ("RSI(2) < 5", "RSI(14) < 25", "RSI(14) < 30")}
S = {k: {(t, i) for i, _, t in v} for k, v in B.items()}
near = lambda a, b: sum(any((t, i + j) in S[b] for j in range(-3, 4)) for t, i in S[a])
for a, b in (("RSI(2) < 5", "RSI(14) < 25"), ("RSI(14) < 25", "RSI(2) < 5"), ("RSI(2) < 5", "RSI(14) < 30")):
    print(f"{a} signals {len(S[a])}: {near(a, b) / len(S[a]):.0%} have {b} within 3 sessions")
P = (("1999", "2026"), ("1999", "2012"), ("2013", "2026"))
b0 = ix[ix < "1999"][-1]   # base at the last 1998 close: windows start at the prior close (stats uses E[-1] / E[0])
win = lambda E, a, b: E[E.index[E.index < a][-1]:b]
print(f"\n{'trigger':14} {'target':8} trades mean%  " + "".join(f"{a}-{b[2:]} CAGR / DD   " for a, b in P))
for k, v in B.items():
    cand = v
    for lab, tp in (("50d avg", t50), ("+15%", .15)):
        E, T = sim(lambda d: set(ST), tp); E = pd.concat([pd.Series([1.], [b0]), E])
        print(f"{k:14} {lab:8} {len(T):5} {T.r.mean() * 100:5.1f}  " + "".join(f"     {stats(win(E, a, b))[0]:5.1f}% / {stats(win(E, a, b))[1]:4.0f}%" for a, b in P))
