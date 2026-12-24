"""The four 'not modelled' gaps of the A+D(+L)+H stack, 2026-12-19, on every stack variant of wheel_stack_late.py:
  1 L booked at the old put's expiry   -> 'as modelled' row vs L marked daily from the trigger day (already in wheel_stack_late)
  2 overlays not compounded on themselves -> every leg's daily $ P&L / wheel-alone equity, applied to the stack's own equity
  3 margin -> daily need: wheel cash-secured (strike notional while a put is open, equity while shares are held) + A spread
    widths + L extra put strike notional - cancelled put; the user's cap is equity + 1 put (one QQQ strike x 100);
    shares held + D/H debits drawn on margin pay T-bill + 1.5% (IBKR-style) on the debit part
  4 assignment instead of cash at expiry -> A short put ITM with the long OTM, and L's own put ITM: assigned shares sold at
    the next open (overnight QQQ move on n shares, $0.005/share); both legs ITM net out (exercise the long)
shortcut: 'all-in' applies 2-4 together on the compounded path; margin interest charged on debits only on share-held days
(rest of the time the wheel's cash covers them); H debit taken as 0.5% of equity while held (not its exact premium).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/stack_realism.py"""
import os
import numpy as np
import pandas as pd
src = open('engine/experiments/wheel_stack_late.py').read()
exec(src[src.index('import os'):src.index('def gap20')])          # e, V, WP, logA, usedR, usedO, take, held, pD, pH, ...

O = t.bars.open.reindex(sess)
nxt_open = pd.Series(O.shift(-1).values, sess).fillna(S)
rate = bt.rate.reindex(sess).ffill().fillna(0) / 252
LW = int(os.environ.get('STACK_LW', 0))   # >0: an A spread assigned before a gap of >= LW calendar days is closed at that close (off = live)
lwgap = pd.Series(np.r_[np.diff(sess.values).astype('timedelta64[D]').astype(int), 1], sess)


def assign_adj(withL, replace):
    """$ P&L change at each expiry from holding assigned shares to the next open instead of closing at the close."""
    a = pd.Series(0.0, sess)
    for _, b, sk, lk, n in logA:
        if S[b] < sk and (lk is None or S[b] >= lk) and not (LW and lwgap[b] >= LW):
            a[b] += n * (nxt_open[b] - S[b]) - 0.005 * n
    if withL:
        for d, j in (usedR if replace else usedO):
            k, nxs, nn, _ = take(d, j)[4]
            if nxs in a.index and S[nxs] < k:
                a[nxs] += nn * (nxt_open[nxs] - S[nxs]) - 0.005 * nn
    return a.cumsum()


def need(withA, withL, replace):
    """Daily cash-secured need / wheel-alone equity (wheel + A widths + L puts), and the debit-days mask."""
    m = pd.Series(0.0, sess)
    for f, k, _, _, c, n in WP:
        m[(sess >= f) & (sess < c)] += k * n
    m[held] = np.maximum(m[held], e[held])
    if withA:
        for a, b, sk, lk, n in logA:
            m[(sess >= a) & (sess < b)] += (sk - (lk or 0)) * n
    if withL:
        for d, j in (usedR if replace else usedO):
            k, nxs, nn, _ = take(d, j)[4]
            m[(sess >= d) & (sess < nxs)] += k * nn
            f2 = take(d, j)[3]
            if replace and f2 is not None:
                f, k2, _, _, c2, n2 = WP[f2]
                m[(sess >= f) & (sess < c2)] -= k2 * n2
    return m / e


def comp(p, extra=0.0):
    """Stack equity with every leg sized on the stack's own equity; extra = daily return drag (margin interest)."""
    r = e.pct_change().fillna(0) + p.diff().fillna(0) / e.shift(1).bfill() - extra
    return e.iloc[0] * (1 + r).cumprod()


cap1 = 100 * S / e                                                     # one extra put as a share of equity
out = ["Stack realism: compounding, margin, assignment, L booking (wheel_stack_late variants, daily marks, close fills).",
       f"{'variant':38s} {'as before CAGR/Shp/DD':24s} {'compounded':24s} {'+assignment':24s} {'all-in (+margin int)':24s}"
       f" edge all-in all/H1/H2   need peak  days>cap"]
for nm, p in V.items():
    wA, wL = 'A+' in nm, 'L ' in nm or '+L+' in nm
    rep = 'replace' in nm
    adj = assign_adj(wL and 'daily' in nm, rep) if wA else 0 * e
    nd = need(wA, wL and 'daily' in nm, rep) if 'as modelled' not in nm else need(wA, False, False)
    deb = (0.01 + 0.005) * held * (nm != 'wheel alone')                  # D + H debits on share-held days, % of equity
    g0, g1, g2 = e + p, comp(p), comp(p + adj)
    g3 = comp(p + adj, deb * (rate + 0.015 / 252))
    out.append(f"{nm:38s} {fs(g0):24s} {fs(g1):24s} {fs(g2):24s} {fs(g3):24s} {edge(g3, 'all'):+6.2f} {edge(g3[IS], 'is'):+6.2f}"
               f" {edge(g3[OOS], 'oos'):+6.2f}   {nd.max():5.2f}x  {(nd > 1 + cap1).mean():6.1%}")
out.append("need = cash-secured need / equity (wheel puts or shares + A widths + L puts); cap = 1 + one put (100 x QQQ) / equity.")
out.append("A spreads and D calendars need a margin account (spread margin); a cash account would block them.")
_tmp = str('engine/reports/stack_realism.txt') + ".tmp"
open(_tmp, 'w').write('\n'.join(out) + '\n')
os.replace(_tmp, 'engine/reports/stack_realism.txt')
print('\n'.join(out))
