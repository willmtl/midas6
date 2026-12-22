"""Two YouTube double calendars, standalone, on EOD chains (closing bid/ask), one trade per week (Monday close entry).
 ravish (olVPaP7OSOM, Theta Profits): front expiry nearest 10 DTE, back = expiry nearest front + 7 days, put strike
   ~1.7% under spot, call ~1.7% over. Exit: close beyond a strike ("touch"), profit >= TP of the debit, or X sessions
   before the front expiry. Variant: skip entries with an FOMC decision before the front expiry.
 tm (JtGW1wNFNIY, "DC Time Machine"): front = first expiry >= 6 days out, back = the next listed expiry (1 day later),
   ~0.35 delta strikes on the front. Transform: once selling the back legs and buying W-wide front wings brings the
   total cash to >= W, the rest is an iron condor that cannot lose: held to the front expiry. Stop: DC mark <= -20% of
   the debit. Else closed at the front expiry close.
Fills: phi = share of the half spread paid (0.5 / 1.0); fees per leg; a missing quote carries the contract's last quote
(<= 5 sessions back), else intrinsic. Book: weekly, f = 10% of equity on the debit. IS <= 2023 | OOS 2024+. Horizons: book sums over 1/2/8 weeks
(~5d/10d/40d; one weekly trade, so no 3d).
  deck-stack exec backend -- env TK=SPY PYTHONPATH=/app python engine/experiments/dcal_video.py"""
import os
import re
import numpy as np
import pandas as pd
from engine import data, vol

TK = os.environ.get('TK', 'SPY')
YEARS = range(2022 if TK == 'SPXW' else 2020, 2027)
FEE, W = (.012, 5.0) if TK == 'SPXW' else (.0065, 1.0)
F = 0.10
FOMC = pd.DatetimeIndex(re.search(r'FOMC = """(.*?)"""', open('engine/experiments/event_straddles.py').read(), re.S)
                        .group(1).split())

ch = pd.concat(data.chain_eod(TK, y) for y in YEARS)
ch = ch[(ch.expiration - ch.date).dt.days <= 25]
Q = dict(zip(zip(ch.date, ch.expiration, ch.right, ch.strike), zip(ch.bid.values, ch.ask.values)))
sess = pd.DatetimeIndex(sorted(ch.date.unique()))
EXP = ch.groupby('date').expiration.unique().map(lambda x: pd.DatetimeIndex(sorted(x)))
STK = ch.groupby(['date', 'expiration']).strike.unique()
del ch


def spot(d):
    """Parity spot on the nearest expiry with >= 1 day left: strike where call and put mids meet."""
    e = next(x for x in EXP[d] if x > d)
    best = None
    for k in STK[(d, e)]:
        c, p = Q.get((d, e, 'C', k)), Q.get((d, e, 'P', k))
        if c and p and min(c[0], p[0]) > 0:
            v = (c[0] + c[1] - p[0] - p[1]) / 2
            if best is None or abs(v) < abs(best[1]):
                best = (k, v)
    return np.nan if best is None else best[0] + best[1]


def px(d, e, r, k, S, sgn, phi):
    """Fill per share, sgn +1 buy / -1 sell; intrinsic if expiring today; unquoted before expiry: the contract's
    last quote over the previous 5 sessions, else intrinsic."""
    q = Q.get((d, e, r, k))
    if e > d and (q is None or q[1] <= 0):
        i = sess.searchsorted(d)
        q = next((p for p in (Q.get((x, e, r, k)) for x in sess[max(i - 5, 0):i][::-1]) if p and p[1] > 0), None)
    if e <= d or q is None or q[1] <= 0:
        return max((k - S) if r == 'P' else (S - k), 0)
    m = (q[0] + q[1]) / 2
    return m + sgn * phi * (q[1] - q[0]) / 2


def dc_value(d, legs, S, phi):
    """Close value of the double calendar (sell longs, buy back shorts). legs: (exp, right, strike, +1 long/-1 short)."""
    return sum(s * px(d, e, r, k, S, -s, phi) for e, r, k, s in legs)


def strike(d, e, target):
    ks = STK.get((d, e))
    return None if ks is None else ks[np.abs(ks - target).argmin()]


def delta_strike(d, e, S, r, want, T):
    best = None
    for k in STK[(d, e)]:
        q = Q.get((d, e, r, k))
        if not q or q[0] <= 0 or abs(k / S - 1) > .1:
            continue
        sig = vol.implied_vol((q[0] + q[1]) / 2, S, k, T, r)
        if sig is None or not np.isfinite(sig):
            continue
        dl = abs(vol.bs_delta(S, k, T, sig, r))
        if best is None or abs(dl - want) < abs(best[1] - want):
            best = (k, dl)
    return best and best[0]


def trade(i, mode, phi, tp=.35, early=2, fomc=False):
    d = sess[i]
    S = spot(d)
    if np.isnan(S):
        return None
    ex = EXP[d]
    if mode == 'ravish':
        fe = ex[np.abs((ex - d).days - 10).argmin()]
        be = ex[np.abs((ex - fe).days - 7).argmin()]
        if be <= fe or (fomc and ((FOMC > d) & (FOMC <= fe)).any()):
            return None
        kp, kc = strike(d, fe, S * .983), strike(d, fe, S * 1.017)
    else:
        later = ex[(ex - d).days >= 6]
        if len(later) < 2:
            return None
        fe, be = later[0], later[1]
        T = max((fe - d).days, 1) / 365
        kp, kc = delta_strike(d, fe, S, 'P', .35, T), delta_strike(d, fe, S, 'C', .35, T)
    if kp is None or kc is None or kp >= kc or kp not in STK.get((d, be), []) or kc not in STK.get((d, be), []):
        return None
    legs = ((fe, 'P', kp, -1), (be, 'P', kp, 1), (fe, 'C', kc, -1), (be, 'C', kc, 1))
    debit = sum(s * px(d, e, r, k, S, s, phi) for e, r, k, s in legs) + 4 * FEE
    if debit <= 0 or fe > sess[-1]:   # front expiry past the data: not settled
        return None
    fi = sess.searchsorted(fe)
    for j in range(i + 1, min(fi, len(sess) - 1) + 1):
        dj = sess[j]
        Sj = spot(dj) if dj < fe else spot_settle(dj)
        if np.isnan(Sj) and dj < fe:   # no parity pair that day: skip the mark
            continue
        val = dc_value(dj, legs, Sj, phi) - 4 * FEE
        if mode == 'ravish':
            if Sj <= kp or Sj >= kc or val - debit >= tp * debit or j >= fi - early:
                return dict(d=d, debit=debit, pnl=val - debit, how='touch' if Sj <= kp or Sj >= kc else
                            'tp' if val - debit >= tp * debit else 'time', n=j - i)
        else:
            if dj < fe:
                cash = -debit + px(dj, be, 'P', kp, Sj, -1, phi) + px(dj, be, 'C', kc, Sj, -1, phi) \
                    - px(dj, fe, 'P', kp - W, Sj, 1, phi) - px(dj, fe, 'C', kc + W, Sj, 1, phi) - 4 * FEE
                if cash >= W:   # transformed: front iron condor kp-W/kp/kc/kc+W, settles at the front expiry
                    ST = spot_settle(fe) if fe in sess else Sj
                    ic = -max(kp - ST, 0) + max(kp - W - ST, 0) - max(ST - kc, 0) + max(ST - kc - W, 0)
                    return dict(d=d, debit=debit, pnl=cash + ic, how='ic', n=j - i)
            if val - debit <= -.2 * debit or dj >= fe:
                return dict(d=d, debit=debit, pnl=val - debit, how='stop' if dj < fe else 'exp', n=j - i)
    return None


def spot_settle(d):
    try:
        return spot(d)
    except StopIteration:
        return np.nan


mon = [i for i in range(len(sess) - 1) if sess[i].weekday() == 0 or sess[i].week != sess[i - 1].week]
sh = lambda r: r.mean() / r.std() * np.sqrt(52) if r.std() > 0 else np.nan
CFG = [('ravish', phi, tp, early, fomc) for phi in (.5, 1.) for tp in (.25, .35, 9) for early in (1, 3) for fomc in (0, 1)] \
    + [('tm', phi, 0, 0, 0) for phi in (.5, 1.)]
print(f"{TK} EOD double calendars, {len(mon)} Mondays {sess[mon[0]]:%Y-%m-%d}..{sess[mon[-1]]:%Y-%m-%d}, fee {FEE}/leg")
for mode, phi, tp, early, fomc in CFG:
    rows = [o for i in mon if (o := trade(i, mode, phi, tp, early, fomc))]
    x = pd.DataFrame(rows).set_index('d')
    r = F * x.pnl / x.debit
    eq = (1 + r).cumprod()
    cagr = eq.iloc[-1] ** (365.25 / ((sess[mon[-1]] - sess[mon[0]]).days + 7)) - 1   # calendar span: skipped Mondays are flat weeks
    t = x.pnl.mean() / x.pnl.std() * np.sqrt(len(x))
    hz = ' '.join(f"{w}w {r.rolling(w).sum().mean():+.2%}" for w in (1, 2, 8))
    lab = f"{mode} phi {phi}" + (f" tp {tp:.0%} out {early}d fomc {'skip' if fomc else 'no'}" if mode == 'ravish' else '')
    print(f"{lab:42s} n {len(x)} debit {x.debit.mean():.2f} ret/debit {(x.pnl / x.debit).mean():+.1%} (t {t:+.1f}) "
          f"win {(x.pnl > 0).mean():.0%} how {dict(x.how.value_counts(normalize=True).round(2))} | f10%: CAGR {cagr:+.1%} "
          f"Sharpe {sh(r):+.2f} DD {(eq / eq.cummax().clip(lower=1) - 1).min():.1%} IS {sh(r[r.index.year <= 2023]):+.2f} "
          f"OOS {sh(r[r.index.year >= 2024]):+.2f} | {hz}", flush=True)
