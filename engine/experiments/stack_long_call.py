"""Monthly rolled long call on top of the live stack (user: "buy spy call every month and just roll"), 2026-12-19.
QQQ (the stack's chains; SPY options are not cached): on the first session of each month close the old call at mid and buy a
new one at |delta| 0.30 / 0.50 / 0.70, ~30 or ~60 DTE, ratio x equity of QQQ notional (0.25 / 0.5); an expiry before the
next roll pays intrinsic. $0.65 a contract a leg. Pair picked on IS (2020-23) by all-in Sharpe, read on OOS (2024+).
Copy of stack_iter_check.py with only the variants, the walk-forward list and the report name changed.
shortcut: the -10% / -20% gap columns ignore the call (it can only lose its premium, ~1-4% of equity); margin interest
ignores the call premium, and so does the cash need: the premium (deep ITM ~ 20% of notional) would take cash the
wheel's puts are secured with, so deep ITM rows need a margin account. Deep ITM grid: |delta| 0.90 / 0.95, 60 DTE (90 not cached),
rolled monthly or once 14 / 21 DTE are left, x0.25 / 0.5 / 1.0 equity (user's 'deep ITM SPY call roll').
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_long_call.py"""
src = open('engine/experiments/stack_iter_check.py').read()
a, b = src.index("base = spread(fr=F3)"), src.index("O = t.bars.open\"\"\"")
calls = '''def lcall(dl, dte, ratio, roll=None, on=None):
    # roll=None: closed + re-bought on the first session of the month, else once <= roll DTE are left; on: held only on those days
    pnl, pos, prev = pd.Series(0.0, sess), None, 0.0
    for d in sess:
        if pos is not None:
            if d >= pos['x']:
                pnl[d] += max(S[d] - pos['k'], 0) * 100 * pos['n'] - prev; pos, prev = None, 0.0
            else:
                q = t.quote(d, 'C', pos['k'], pos['x'])
                if q and q[1] > 0:
                    pos['m'] = (q[0] + q[1]) / 2
                pnl[d] += pos['m'] * 100 * pos['n'] - prev; prev = pos['m'] * 100 * pos['n']
                if ((d in allf) if roll is None else (pos['x'] - d).days <= roll) or (on is not None and d not in on):
                    pnl[d] -= 0.65 * pos['n']; pos, prev = None, 0.0
        s = t.surface(d, 'C', bt.rate.get(d, 0)) if pos is None and (d in allf or roll is not None or on is not None) and (on is None or d in on) else None
        if s is not None and len(s):
            c = s[(s.dte - dte).abs() == (s.dte - dte).abs().min()]
            c = c[(c.expiration == c.expiration.min()) & (c.ask > 0)]
            c = c.iloc[(c.delta.abs() - dl).abs().argmin()]
            n = max(1, round(ratio * e[d] / (100 * S[d])))
            pos = dict(k=c.strike, x=c.expiration, n=n, m=(c.bid + c.ask) / 2)
            pnl[d] -= 0.65 * n; prev = pos['m'] * 100 * n
    return pnl.cumsum()
S4p, S4l = spread(fr=F3, k=4)
add('base (mid)', (S4p, S4l))
for dl in (0.30, 0.50, 0.70):
    for dte in (30, 60):
        for r_ in (0.25, 0.5):
            add(f'call {dl:.2f}d {dte}DTE x{r_}', (S4p + lcall(dl, dte, r_), S4l))
for dl in (0.90, 0.95):                                                # deep ITM roll (user's description): 60 DTE = chain cache max
    for roll in (None, 14, 21):
        for r_ in (0.25, 0.5, 1.0):
            add(f'deep call {dl:.2f}d 60DTE roll {roll or "monthly"} x{r_}', (S4p + lcall(dl, 60, r_, roll), S4l))
'''
src = src[:a] + calls + src[b:]
src = src.replace("ks = [nm for nm in G if 'take' in nm and 'held' not in nm]", "ks = [nm for nm in G if nm != 'wheel alone']")
src = src.replace("reports/stack_iter_check.txt", "reports/stack_long_call.txt")  # both the realism table (w) and the checks (a)
exec(src)
