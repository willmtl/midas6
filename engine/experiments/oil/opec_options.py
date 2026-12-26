"""OPEC+ meeting days: USO implied move vs realized, long straddle vs short iron fly (like cpi_iron_fly.py).
Events: OPEC / OPEC+ ministerial meetings (ONOMM), the eight-country voluntary-cut calls and JMMC meetings, 2020-06..2025.
Source: OPEC press releases (opec.org press room) and news coverage, listed from memory: dates are unverified, check before
trading. 2026 left out (not reliably known). A weekend meeting counts from the next session.
Trade: enter at 15:50 on the last session before the meeting date, exit at 15:50 on the first session on/after it (decisions land in
US hours or over the weekend); variant exit one session later. Nearest expiration after the exit, ATM strike (nearest the parity
spot). Long straddle: buy at the ask, sell at the bid. Short iron fly: sell the straddle at the bid, buy wings at the ask 1.0x / 1.5x
the implied move away (nearest listed strikes), close at the opposite side; return per $ of max risk (widest wing - credit).
$0.65 per contract per leg. Control: the same trade over every other session pair with the same gap (1 session, or Friday->Monday).
Implied move = straddle mid / spot (to expiry; also per session = / sqrt(sessions to expiry)); realized = |spot exit / spot entry - 1| (15:50 parity spots). IS = 2020-2023, OOS = 2024-2025.
Usage: deck-stack exec backend -- env PYTHONPATH=. timeout 1800 python -W ignore engine/experiments/oil/opec_options.py > engine/reports/oil_opec_options.txt"""
import numpy as np
import pandas as pd
from engine.experiments.oil._lib import FEE, chains, spot, stats

EV = pd.to_datetime([
    '2020-06-06', '2020-07-15', '2020-08-19', '2020-09-17', '2020-10-19', '2020-12-03',
    '2021-01-05', '2021-02-03', '2021-03-04', '2021-04-01', '2021-04-28', '2021-06-01', '2021-07-18', '2021-09-01',
    '2021-10-04', '2021-11-04', '2021-12-02',
    '2022-01-04', '2022-02-02', '2022-03-02', '2022-03-31', '2022-05-05', '2022-06-02', '2022-06-30', '2022-08-03',
    '2022-09-05', '2022-10-05', '2022-12-04',
    '2023-02-01', '2023-04-02', '2023-06-04', '2023-08-04', '2023-10-04', '2023-11-30',
    '2024-02-01', '2024-03-03', '2024-04-03', '2024-06-02', '2024-10-02', '2024-12-05',
    '2025-02-03', '2025-03-03', '2025-04-03', '2025-05-03', '2025-05-31', '2025-07-05', '2025-08-03', '2025-09-07',
    '2025-10-05', '2025-11-02', '2025-11-30'])

ch = chains('USO')
days = pd.DatetimeIndex(sorted(d for d in ch if d >= pd.Timestamp('2020-06-01')))
S = pd.Series({d: spot(ch[d]) for d in days})


def q(c, exp, k, r):
    x = c[(c.expiration == exp) & np.isclose(c.strike, k) & (c.right == r)]
    return (x.bid.iloc[0], x.ask.iloc[0]) if len(x) else (np.nan, np.nan)


def trade(d0, d1):
    """long straddle return (% of spot), implied and realized move, iron fly returns per max risk for each wing multiple"""
    c0, c1, s0, s1 = ch[d0], ch[d1], S[d0], S[d1]
    if not (s0 > 0 and s1 > 0):
        return None
    ex = sorted(e for e in c0.expiration.unique() if e > d1)
    if not ex:
        return None
    exp = ex[0]; e0 = c0[c0.expiration == exp]
    ks = np.array(sorted(set(e0[e0.right == 'C'].strike) & set(e0[e0.right == 'P'].strike)))
    if not len(ks):
        return None
    k = ks[np.abs(ks - s0).argmin()]
    (cb0, ca0), (pb0, pa0), (cb1, ca1), (pb1, pa1) = q(c0, exp, k, 'C'), q(c0, exp, k, 'P'), q(c1, exp, k, 'C'), q(c1, exp, k, 'P')
    if np.isnan([cb0, ca0, pb0, pa0, cb1, ca1, pb1, pa1]).any():
        return None
    im = (cb0 + ca0 + pb0 + pa0) / 2 / s0
    n = max(np.busday_count(d0.date(), exp.date()), 1)   # sessions to expiry (holidays ignored)
    out = dict(d0=d0, d1=d1, im=im, ims=im / n ** .5, rm=abs(s1 / s0 - 1), long=(cb1 + pb1 - ca0 - pa0 - 4 * FEE) / s0)
    for m in (1.0, 1.5):
        kc, kp = ks[np.abs(ks - k * (1 + m * im)).argmin()], ks[np.abs(ks - k * (1 - m * im)).argmin()]
        if kc <= k or kp >= k:
            out[f'fly{m}'] = out[f'flys{m}'] = np.nan; continue
        (wcb0, wca0), (wpb0, wpa0), (wcb1, wca1), (wpb1, wpa1) = q(c0, exp, kc, 'C'), q(c0, exp, kp, 'P'), q(c1, exp, kc, 'C'), q(c1, exp, kp, 'P')
        cr = cb0 + pb0 - wca0 - wpa0
        risk = max(kc - k, k - kp) - cr
        pnl = cr - (ca1 + pa1 - wcb1 - wpb1) - 8 * FEE
        out[f'fly{m}'] = pnl / risk if risk > 0 else np.nan
        out[f'flys{m}'] = pnl / s0
    return out


pos = {d: i for i, d in enumerate(days)}
ev_pairs = []
for e in EV:
    a, b = days[days < e], days[days >= e]
    if len(a) and len(b) > 1:
        ev_pairs.append((e, a[-1], b[0], b[1]))
evd0 = {p[1] for p in ev_pairs}
R = []
for e, d0, d1, d2 in ev_pairs:
    for v, x in (('exit on/after meeting', d1), ('exit one session later', d2)):
        t = trade(d0, x)
        if t:
            R.append(dict(t, ev=e, var=v, gap=pos[x] - pos[d0], wkend=(x - d0).days > 1))
R = pd.DataFrame(R)
C = []
for i in range(len(days) - 2):
    d0 = days[i]
    if d0 in evd0:
        continue
    for g in (1, 2):
        t = trade(d0, days[i + g])
        if t:
            C.append(dict(t, gap=g, wkend=(days[i + g] - d0).days > 1 and g == 1))
C = pd.DataFrame(C)

print(f"{len(ev_pairs)} OPEC+ events with chains; control session pairs {len(C)}")
for v, gap in (('exit on/after meeting', 1), ('exit one session later', 2)):
    r = R[R['var'] == v]
    print(f"\n== {v} ({len(r)} events)")
    print(f"  implied move median {r.im.median():.2%} vs control {C[C.gap == gap].im.median():.2%}; realized median {r.rm.median():.2%} "
          f"vs control {C[C.gap == gap].rm.median():.2%}; realized / implied median {(r.rm / r.im).median():.2f} vs control {(C[C.gap == gap].rm / C[C.gap == gap].im).median():.2f}")
    print(f"  per-session implied move (straddle / spot / sqrt(sessions to expiry)) median {r.ims.median():.2%} vs control {C[C.gap == gap].ims.median():.2%}; "
          f"realized / per-session implied median {(r.rm / r.ims).median():.2f} vs control {(C[C.gap == gap].rm / C[C.gap == gap].ims).median():.2f}")
    if gap == 1:
        for w in (False, True):
            rr, cc = r[r.wkend == w], C[(C.gap == 1) & (C.wkend == w)]
            print(f"  {'weekend' if w else 'weekday'} meetings n {len(rr)}: realized / implied median {(rr.rm / rr.im).median():.2f} vs control {(cc.rm / cc.im).median():.2f} (n {len(cc)})")
    is_ = r.d0.dt.year <= 2023; cis = C.d0.dt.year <= 2023; cg = C.gap == gap
    for col, lbl in (('long', 'long straddle (% of spot)'), ('fly1.0', 'short iron fly 1.0x (per max risk)'), ('fly1.5', 'short iron fly 1.5x (per max risk)'),
                     ('flys1.0', 'short iron fly 1.0x (% of spot)'), ('flys1.5', 'short iron fly 1.5x (% of spot)')):
        for w, m, cm in (('IS', is_, cis), ('OOS', ~is_, ~cis)):
            print(stats(r[col][m], f"{lbl} OPEC [{w}]", 48))
            print(stats(C[col][cm & cg], f"{lbl} control [{w}]", 48))
    print("  biggest long-straddle events: " + ", ".join(f"{a:%Y-%m-%d} {b:+.1%}" for a, b in r.nlargest(5, 'long')[['ev', 'long']].itertuples(index=False)))
    print("  worst fly 1.0x events: " + ", ".join(f"{a:%Y-%m-%d} {b:+.0%}" for a, b in r.nsmallest(5, 'fly1.0')[['ev', 'fly1.0']].itertuples(index=False)))
