"""The live stack in long bear markets (RESEARCH_LOG TODO 2026-12-21 ThetaData list, item 1): wheel_synth_crash.py's synthetic
QQQ wheel (BS at VXN x m, calls on down days, m calibrated to the real wheel's 2020-03+ CAGR) plus the stack's legs, all
Black-Scholes at the same flat vol, marked daily:
  A  held-shares bull put 0.10/0.02 delta, 5 sessions, x2 per 100 shares, on held days with no option open
  3D weekly double calendar: short 5-session 0.15-delta put + call, long the same strikes ~30 DTE, debit 3% of equity,
     closed at the short expiry (long legs at BS with the time left)
  H  2/8% OTM put spread, 30 DTE, x1 equity notional, bought monthly and re-bought after a +3% rally from the last buy;
     take profit at 4x debit, then wait for the next monthly buy ("A+3D take 4x, wait")
shortcut: flat vol (no skew, no term structure): put spreads and calendars are mispriced in crashes, when skew and the
VXN term inversion matter most; legs pay 0.02% of spot per share per leg. Ranks the bear-market tail, not a fill model.
Periods: 2020-03+ (vs the real stack 44.90 / 2.36 / -10.98), 1999-03+, dot-com 2000-03..2002-10, GFC 2007-10..2009-03.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/stack_synth_bear.py"""
import os
import numpy as np
import pandas as pd
from engine.experiments.wheel_synth_crash import S, iv, r, norm, sim, cagr

COST = 0.0002


def bsT(s, k, v, rr, right, T):
    if T <= 0:
        return max(k - s, 0) if right == 'P' else max(s - k, 0)
    d1 = (np.log(s / k) + (rr + v * v / 2) * T) / (v * np.sqrt(T)); d2 = d1 - v * np.sqrt(T)
    return k * np.exp(-rr * T) * norm.cdf(-d2) - s * norm.cdf(-d1) if right == 'P' else s * norm.cdf(d1) - k * np.exp(-rr * T) * norm.cdf(d2)


def kdelta(s, v, rr, right, dl, T):                              # strike with |delta| = dl
    z = norm.inv_cdf(dl) if right == 'C' else -norm.inv_cdf(dl)
    return s * np.exp(-z * v * np.sqrt(T) + (rr + v * v / 2) * T)


def stack(m, start, end=None, legs='A3DH'):
    s, v, rr = S[start:end], iv[start:end] * m, r[start:end]
    idx = s.index
    cash, sh, opt = 1.0, 0.0, None
    A = D = H = None                                            # open legs
    hbuy, eq, part = None, [], {k: [] for k in ('wheel', 'A', 'D', 'H')}
    mark = lambda i, legl: sum(n * bsT(s.iloc[i], k, v.iloc[i], rr.iloc[i], rt, max((x - idx[i]).days, 0) / 365) for k, rt, x, n in legl)
    for i, d in enumerate(idx):
        p, sv, ri = s.iloc[i], v.iloc[i], rr.iloc[i]
        cash *= 1 + (ri + (0.01 if cash < 0 else 0)) / 252
        prev = {k: 0.0 for k in part}
        cA = cD = cH = 0.0                                       # realised leg cash today
        if opt and i >= opt[2]:
            k, right, _, n = opt
            if right == 'P' and p < k: cash -= k * n; sh = n
            if right == 'C' and p > k: cash += k * sh; sh = 0
            opt = None
        for name in ('A', 'D', 'H'):                             # leg expiries
            L = {'A': A, 'D': D, 'H': H}[name]
            if L is not None and d >= L['x']:
                val = mark(i, L['legs']); cash += val - COST * p * L['nl']
                if name == 'A': A = None
                elif name == 'D': D = None
                else: H = None
        if H is not None and mark(i, H['legs']) >= 4 * H['debit']:   # take profit, wait for the next monthly buy
            cash += mark(i, H['legs']) - COST * p * H['nl']; H = None; hbuy = None
        eq_now = cash + sh * p + sum(mark(i, L['legs']) for L in (A, D, H) if L) \
            - (opt[3] * bsT(p, opt[0], sv, ri, opt[1], max(opt[2] - i, 0) * 1.4 / 365) if opt else 0.0)   # marked book, as in eq
        if opt is None and i + 5 < len(s) and sh > 0 and (p < s.iloc[i - 1]):
            k = kdelta(p, sv, ri, 'C', 0.5, 7 / 365); cash += bsT(p, k, sv, ri, 'C', 7 / 365) * sh; opt = (k, 'C', i + 5, sh)
        elif opt is None and i + 5 < len(s) and sh == 0:
            k = kdelta(p, sv, ri, 'P', 0.2, 7 / 365); n = cash / k
            cash += bsT(p, k, sv, ri, 'P', 7 / 365) * n; opt = (k, 'P', i + 5, n)
        if 'A' in legs and A is None and sh > 0 and opt is None and i + 5 < len(s):
            x = idx[i + 5]; T = (x - d).days / 365
            k1, k2 = kdelta(p, sv, ri, 'P', 0.10, T), kdelta(p, sv, ri, 'P', 0.02, T)
            A = dict(x=x, legs=[(k1, 'P', x, -2 * sh), (k2, 'P', x, 2 * sh)], nl=4 * sh); cash += -mark(i, A['legs']) - COST * p * A['nl']
        if 'D' in legs and D is None and i + 5 < len(s):
            x = idx[i + 5]; T7, x30 = (x - d).days / 365, d + pd.Timedelta(days=30)
            kp, kc = kdelta(p, sv, ri, 'P', 0.15, T7), kdelta(p, sv, ri, 'C', 0.15, T7)
            unit = [(kp, 'P', x, -1), (kp, 'P', x30, 1), (kc, 'C', x, -1), (kc, 'C', x30, 1)]
            deb = mark(i, unit)
            if deb > 0:
                n = 0.03 * eq_now / deb
                D = dict(x=x, legs=[(k, rt, xx, n * q) for k, rt, xx, q in unit], nl=4 * n); cash -= deb * n + COST * p * D['nl']
        if 'H' in legs:
            month = i == 0 or idx[i - 1].month != d.month
            rally = hbuy is not None and p >= 1.03 * hbuy
            if (month or rally) and i + 21 < len(s):
                if H is not None:
                    cash += mark(i, H['legs']) - COST * p * H['nl']
                # 30 calendar days, snapped back to a session (a weekend/holiday expiry settled at intrinsic a session or more late)
                x = idx[min(idx.searchsorted(d + pd.Timedelta(days=30), side='right') - 1, len(idx) - 1)]; n = eq_now / p
                lg = [(0.98 * p, 'P', x, n), (0.92 * p, 'P', x, -n)]
                deb = mark(i, lg); H = dict(x=x, legs=lg, nl=2 * n, debit=deb); cash -= deb + COST * p * H['nl']; hbuy = p
        w_opt = -(opt[3] * bsT(p, opt[0], sv, ri, opt[1], max(opt[2] - i, 0) * 1.4 / 365)) if opt else 0.0
        mA, mD, mH = (mark(i, L['legs']) if L else 0.0 for L in (A, D, H))
        eq.append(cash + sh * p + w_opt + mA + mD + mH)
        part['A'].append(mA); part['D'].append(mD); part['H'].append(mH)
    return pd.Series(eq, idx)


def leg_pnl(m, start, end=None):
    """each leg's contribution = stack minus stack without that leg (same path, own compounding)."""
    full = stack(m, start, end)
    return full, {lg: full - stack(m, start, end, legs='A3DH'.replace(lg if lg != 'D' else '3D', '')) for lg in ('A', 'D', 'H')}


def metrics(e):
    r_ = e.pct_change().dropna(); yrs = (e.index[-1] - e.index[0]).days / 365.25
    dd = e / e.cummax().clip(lower=1) - 1; mo = e.resample('ME').last().pct_change().dropna()
    g, l = r_.clip(lower=0).sum(), -r_.clip(upper=0).sum()
    down = r_[r_ < 0]; c = (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1
    return dict(cagr=100 * c, dd=100 * dd.min(), sharpe=r_.mean() / r_.std() * 252 ** .5, omega=g / l,
                sortino=r_.mean() / np.sqrt((down ** 2).sum() / len(r_)) * 252 ** .5,
                cvar5m=100 * mo[mo <= mo.quantile(.05)].mean(), martin=100 * c / (100 * np.sqrt((dd ** 2).mean())),
                worst_day=100 * r_.min(), worst_month=100 * mo.min())


if __name__ == '__main__':
    lo, hi = 0.3, 2.0
    for _ in range(25):                                          # same calibration as wheel_synth_crash (calls on down days)
        m = (lo + hi) / 2; lo, hi = (m, hi) if cagr(sim(m, True, '2020-03-02')) < .3131 else (lo, m)
    out = [f"synthetic stack, BS at VXN x m, m = {m:.3f} (wheel calibrated to 31.31% CAGR 2020-03+); real stack 2020-03+: 44.90 / 2.36 / -10.98",
           "| period | book | CAGR | DD | Sharpe | Omega | Sortino | CVaR5 month | Martin | worst day | worst month |", "|---" * 11 + "|"]
    for lab, a, b in (('2020-03+', '2020-03-02', None), ('1999-03+', '1999-03-10', None),
                      ('dot-com 2000-03..2002-10', '2000-03-10', '2002-10-09'), ('GFC 2007-10..2009-03', '2007-10-31', '2009-03-09')):
        for book, f in (('wheel', lambda: sim(m, True, a, b)), ('stack', lambda: stack(m, a, b)),
                        ('stack no H', lambda: stack(m, a, b, 'A3D')), ('stack no 3D', lambda: stack(m, a, b, 'AH')),
                        ('stack no A', lambda: stack(m, a, b, '3DH'))):
            x = metrics(f())
            out.append(f"| {lab} | {book} | " + " | ".join(f"{x[k]:.2f}" for k in ('cagr', 'dd', 'sharpe', 'omega', 'sortino', 'cvar5m', 'martin', 'worst_day', 'worst_month')) + " |")
        e = stack(m, a, b); dd = e / e.cummax().clip(lower=1) - 1; tr = dd.idxmin(); pk = e[:tr].idxmax()
        legs = {lg: stack(m, a, b, rest) for lg, rest in (('A', '3DH'), ('3D', 'AH'), ('H', 'A3D'))}
        out.append(f"  max-DD window {pk.date()}..{tr.date()} ({100 * dd.min():.1f}%); drop with each leg removed: "
                   + ", ".join(f"no {lg} {100 * (x[tr] / x[pk] - 1):.1f}%" for lg, x in legs.items())
                   + f"; wheel alone {100 * (sim(m, True, a, b)[tr] / sim(m, True, a, b)[pk] - 1):.1f}%")
        print("\n".join(out[-6:]), flush=True)
    _tmp = str('engine/reports/stack_synth_bear.md') + ".tmp"
    open(_tmp, 'w').write(__doc__ + "\n```\n" + "\n".join(out) + "\n```\n")
    os.replace(_tmp, 'engine/reports/stack_synth_bear.md')
