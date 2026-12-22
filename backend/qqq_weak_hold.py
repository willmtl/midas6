"""Scanner vs the simple version: hold SPY; while QQQ is weak (below 200d or 10%+ off its high) and for 42 sessions after
the last weak close, hold QQQ instead. Close-to-close, switch the day after the signal. Scanner = weak_combo.py all 68,
RSI(2) < 5, 5 slots, idle in SPY. 1999+, no costs, same 68 survivors for the scanner only.
Run: deck-stack exec backend -- python qqq_weak_hold.py
"""
exec(open("weak_combo.py").read().split("spy = pd.Series(spy_c, ix)")[0])
qr, sr = q.pct_change().values, pd.Series(spy_c, ix).pct_change().values
on = pd.Series(weak).rolling(42, min_periods=1).max().shift(1).fillna(0).values.astype(bool)  # weak in the last 42 closes
wk = pd.Series(weak).shift(1).fillna(False).values.astype(bool)
eq = lambda r: pd.Series(np.cumprod(1 + np.nan_to_num(r)), ix)
b0 = ix[ix < "1999"][-1]   # base at the last 1998 close: windows start at the prior close (stats uses E[-1] / E[0])
win = lambda e, a, b: e[e.index[e.index < a][-1]:b]
S = {"SPY buy and hold": eq(sr), "QQQ buy and hold": eq(qr),
     "SPY, QQQ while weak + 42d": eq(np.where(on, qr, sr)), "SPY, QQQ only while weak": eq(np.where(wk, qr, sr)),
     "SPY, cash while weak": eq(np.where(wk, 0, sr))}
for tp in (None, .15):
    S[f"scanner all 68 RSI(2), {'+15%' if tp else 'no target'}"] = pd.concat([pd.Series([1.], [b0]), sim(lambda d: set(ST), tp)[0]])
print(f"QQQ held {on[ix >= '1999'].mean():.0%} of days (weak + 42d), {wk[ix >= '1999'].mean():.0%} while weak")
print(f"{'':38}" + "".join(f"{a}-{b[2:]:>3}  CAGR    DD    " for a, b in (("1999", "2026"), ("1999", "2012"), ("2013", "2026"))))
for k, e in S.items():
    print(f"{k:38}" + "".join(f"         {stats(win(e, a, b))[0]:5.1f}% {stats(win(e, a, b))[1]:4.0f}%  " for a, b in (("1999", "2026"), ("1999", "2012"), ("2013", "2026"))))
