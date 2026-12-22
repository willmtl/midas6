"""Double calendar D (0.15 delta, 7d short / ~30d long) two ways, 2026-12-19:
  1 keep the long legs: buy the ~L-day put and call once, sell fresh 7d shorts against them each week ('same' = at the long
    strikes, 'diag' = at a fresh 0.15 delta, i.e. a double diagonal) until the long has < ROLL days left, then sell the longs
    and start a new cycle. Baseline 'weekly' = D as in the stack: all four legs closed and reopened every week.
  2 calendars alone as the whole account: f = weekly debit as % of equity, rest in T-bills, no wheel.
Sizing: a cycle's contracts are fixed at its start so its first net debit = f x equity; P&L booked at each short expiry
(longs marked at mid there). Fills phi of the way from mid to the far side, $0.65/leg. A long's missing quote carries its last mid;
other missing quotes (expiring shorts) are valued at intrinsic.
shortcut: weekly booking (not daily marks) for every variant here, so compare variants with each other, not with the
2.02 daily-marked stack.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/dcal_keep.py"""
import numpy as np
import pandas as pd
exec(open('engine/experiments/wheel_dcal_fix.py').read().split('miss = sorted')[0])   # e, W, dc, bt, sess, edge, fs, IS, OOS
from engine.experiments.wheel_ideas_batch6 import legs
from engine.experiments.wheel import stats

L_ = open('engine/experiments/wheel_leads_combo.py').read().splitlines()
HB = {}
exec('\n'.join(L_[:23] + L_[93:125]), HB)
pH = HB['overlay_b'](e, otm=0.03, k=1e9)
S = W.S
wid = {d: (sk - lk) / S[d] for d, _, sk, lk, _ in W.LOG}
kA = lambda d: np.floor(min(2, 0.15 / wid.get(d, np.inf)) * e[d] / S[d] / 100) * 100 * S[d] / e[d]
pA = W.path(W.HN, k=kA, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)[0] - e

t, D, FEE = bt.t['QQQ'], 0.15, 0.0065


def px(day, side, K, exp, S1, phi, sgn, last=None):
    """Fill per share: sgn +1 buy, -1 sell; a missing quote before expiry carries `last` (the leg's last mid),
    otherwise intrinsic."""
    q = t.quote(day, side, K, exp)
    if q is None:
        if last is not None and day < exp:
            return last
        return max((S1 - K) if side == 'C' else (K - S1), 0)
    return (q[0] + q[1]) / 2 + sgn * phi * (q[1] - q[0]) / 2


def pick(ch, side):
    g = ch[ch.bid > 0]
    return g.index[(g.delta.abs() - D).abs().argmin()]


def cycles(mode, L=30, ROLL=14, phi=0.0):
    """Rows (book day, start day, return on the cycle's first net debit) per short expiry."""
    rows, i = [], 0
    while i < len(sess) - 1:
        d = sess[i]; s7, sl = legs(t, bt, d, 7), legs(t, bt, d, L, 7)
        if s7 is None or sl is None:
            i += 1; continue
        Kl = {}
        for j, side in enumerate('PC'):
            K = pick(s7[j], side)
            if K not in sl[j].index:
                break
            Kl[side] = (K, sl[j].loc[K].expiration)
        else:
            S0 = t.close[d]
            lcost = sum(px(d, s, K, x, S0, phi, 1) for s, (K, x) in Kl.items()) + 2 * FEE
            lmark, debit, start, cash = lcost, None, d, -lcost
            lm = {s: px(d, s, K, x, S0, 0.0, 0) for s, (K, x) in Kl.items()}   # each long's last mid (carried over quote gaps)
            while True:          # weekly shorts against the same longs
                s7 = legs(t, bt, d, 7)
                lexp = min(x for _, x in Kl.values())
                if s7 is None or (lexp - d).days < ROLL or (mode == 'weekly' and d != start):
                    break
                ks = {}
                for j, side in enumerate('PC'):
                    ks[side] = (Kl[side][0] if mode != 'diag' else pick(s7[j], side), s7[j].expiration.iloc[0])
                    if ks[side][0] not in s7[j].index:
                        ks[side] = (s7[j].index[np.abs(s7[j].index - ks[side][0]).argmin()], ks[side][1])
                k = np.searchsorted(sess, ks['P'][1], side='right') - 1
                if k <= sess.get_loc(d):
                    break
                credit = sum(px(d, s, K, x, S0, phi, -1) for s, (K, x) in ks.items()) - 2 * FEE
                if debit is None:
                    debit = lcost - credit
                x = sess[k]; S1 = t.close[x]
                buyback = sum(px(x, s, K, xx, S1, phi, 1) for s, (K, xx) in ks.items()) + 2 * FEE
                lm = {s: px(x, s, K, xx, S1, 0.0, 0, lm[s]) for s, (K, xx) in Kl.items()}
                newmark = sum(lm.values())
                rows.append((x, start, (credit - buyback + newmark - lmark) / debit))
                lmark, d, S0 = newmark, x, S1
            if debit is None:
                i += 1; continue
            # sell the longs at this session: swap the last mark for the fill
            sale = sum(px(d, s, K, x, t.close[d], phi, -1, lm[s]) for s, (K, x) in Kl.items()) - 2 * FEE
            b, s0, r = rows[-1]
            rows[-1] = (b, s0, r + (sale - lmark) / debit)
            i = sess.get_loc(d)
            continue
        i += 1
    return pd.DataFrame(rows, columns=['x', 'start', 'r'])


def on_wheel(cy, f, base):
    pnl = f * base.reindex(cy.start).values * cy.r.values
    return pd.Series(pnl, cy.x.values).groupby(level=0).sum().reindex(base.index, fill_value=0).cumsum()


def alone(cy, f):
    """Whole account: P&L sized on equity at the cycle start, idle cash at the T-bill rate."""
    rate = bt.rate.reindex(sess).ffill().fillna(0) / 252
    by = {x: list(zip(g.start, g.r)) for x, g in cy.groupby('x')}
    E, out = 1.0, {}
    for d in sess:
        E *= 1 + rate[d] * (1 - f)
        E = max(E + sum(f * out.get(s, E) * r for s, r in by.get(d, [])), 1e-9)
        out[d] = E
    return pd.Series(out)


def row(name, g):
    s, a, b = stats(g), stats(g[IS]), stats(g[OOS])
    return f"  {name:34s} {s['cagr']*100:7.2f}/{s['sharpe']:5.2f}/{s['max_dd']*100:7.2f}  H1 {a['sharpe']:5.2f}  H2 {b['sharpe']:5.2f}"


if __name__ == '__main__':
    V = {}
    for phi in (0.0, 0.25):
        for nm, kw in (('weekly', {}), ('same', {}), ('diag', {}), ('same L45', dict(L=45)), ('diag L45', dict(L=45)),
                       ('same roll10', dict(ROLL=10))):
            V[(nm, phi)] = cycles(nm.split()[0], phi=phi, **kw)
    print("== 1 per cycle-week, return on the cycle's first debit (weekly booking) ==")
    for (nm, phi), cy in V.items():
        r = cy.r; w = cy.groupby('start').r.sum()
        print(f"  {nm:12s} fill {phi:.2f}: weeks {len(r):4d} cycles {len(w):4d}  mean/wk {r.mean():+.2%} t {r.mean()/r.std()*len(r)**.5:+.2f}"
              f"  per cycle {w.mean():+.2%}  worst wk {r.min():+.0%}  H1 {r[cy.x <= '2023-12-31'].mean():+.2%} H2 {r[cy.x > '2023-12-31'].mean():+.2%}")
    print("\n== on the stack, 1% per week: A + D-variant + H (weekly-booked D) ==")
    print(row('wheel alone', e))
    for (nm, phi), cy in V.items():
        g = e + pA + pH + on_wheel(cy, 0.01, e)
        print(row(f"A+{nm}+H fill {phi:.2f}", g) + f"  edge {edge(g, 'all'):+.2f}/{edge(g[IS], 'is'):+.2f}/{edge(g[OOS], 'oos'):+.2f}")
    print("\n== 2 calendars alone, whole account (no wheel), f = weekly debit % of equity ==")
    print(row('QQQ buy & hold', t.close.reindex(sess).ffill()))
    for nm in ('weekly', 'same', 'diag'):
        for phi in (0.0, 0.25):
            for f in (0.01, 0.02, 0.05, 0.10, 0.20):
                print(row(f"{nm} fill {phi:.2f} f {f:.0%}", alone(V[(nm, phi)], f)))
