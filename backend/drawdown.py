"""Cutting the scanner's drawdown (weak_combo.py all 68, RSI(2) < 5, 5 slots, 50d-average target clipped 10-30%).
Idle slots: SPY / cash (0%) / SPY only while SPY is above its 200d (else cash; close-to-close, overnight gap ignored).
Stock stop at the close: -10 / -15 / -20%. No new buys when QQQ is 25%+ off its high. Worst drawdown dates shown.
1999+, no costs, same 68 survivors. Run: deck-stack exec backend -- python drawdown.py
"""
exec(open("weak_combo.py").read().split("spy = pd.Series(spy_c, ix)")[0])
C = pd.DataFrame({t: D[t].Close for t in ST})
ma50, col = (C.rolling(50).mean() / C - 1).values, {t: j for j, t in enumerate(ST)}
t50 = lambda t, i: float(np.clip(np.nan_to_num(ma50[i, col[t]], nan=.15), .1, .3))
spy = pd.Series(spy_c, ix)
up = (spy > spy.rolling(200).mean()).shift(1).fillna(False).values
trend = np.cumprod(np.where(up, np.nan_to_num(spy.pct_change().values), 0) + 1)
IDLE = {"SPY": (spy_o, spy_c), "cash": (np.ones(N), np.ones(N)), "SPY > 200d else cash": (np.r_[1, trend[:-1]], trend)}
off = (q / q.rolling(252, min_periods=1).max() - 1).values
ALL, NOCRASH = lambda d: set(ST), lambda d: set() if off[d] <= -.25 else set(ST)
P = (("1999", "2026"), ("1999", "2012"), ("2013", "2026"))
W = lambda E, a, b: pd.concat([E[E.index < a].iloc[-1:], E[a:b]])  # window with its base at the prior close (stats uses E[-1]/E[0])
B0 = pd.Series([1.0], [ix[ix < "1999-01-01"][-1]])  # sim starts with 1.0 at the last 1998 close


def dd_when(E):  # peak and trough of the worst drawdown
    u = E / E.cummax() - 1
    return f"{E[:u.idxmin()].idxmax().date()} > {u.idxmin().date()}"


print(f"{'idle':22} {'stop':5} {'QQQ -25%':8} trades  " + "".join(f"{a}-{b[2:]} CAGR / DD   " for a, b in P) + "  worst DD")
for lab, f in (("SPY", spy), ("cash", None), ("SPY > 200d else cash", pd.Series(trend, ix))):
    if f is not None:
        E = f[f.index >= ix[ix < "1999-01-01"][-1]]
        print(f"{lab + ' alone':22} {'':5} {'':8} {'':6}  " + "".join(f"     {stats(W(E, a, b))[0]:5.1f}% / {stats(W(E, a, b))[1]:4.0f}%" for a, b in P) + f"   {dd_when(E)}")
for lab, (so, sc) in IDLE.items():
    spy_o, spy_c = so, sc
    for st in (None, .1, .15, .2):
        for nm, names in (("buy", ALL), ("skip", NOCRASH)):
            if nm == "skip" and st not in (None, .15):
                continue
            E, T = sim(names, t50, stop=st); E = pd.concat([B0, E])
            print(f"{lab:22} {'-%d%%' % (st * 100) if st else 'none':5} {nm:8} {len(T):5}  "
                  + "".join(f"     {stats(W(E, a, b))[0]:5.1f}% / {stats(W(E, a, b))[1]:4.0f}%" for a, b in P) + f"   {dd_when(E)}")
