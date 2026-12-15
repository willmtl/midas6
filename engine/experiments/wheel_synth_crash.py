"""Synthetic QQQ wheel back to 1999 to see the dot-com (2000-02) and 2008 crashes, which the 2020+ option data never saw.
Black-Scholes prices from total-return QQQ closes and implied vol = VXN (VIX x median VXN/VIX before 2001-02) x m.
Rules, simplified: when flat sell a 5-session (7-day) 0.20-delta put on all cash; assigned if the close at expiry is
under the strike; holding shares, sell a 5-session 0.50-delta call (every week, or only on down days to mimic
down+intra); called away above the strike. No rolls, no earnings skip, no spread beyond m; cash earns the T-bill.
m is calibrated so 2020-03..2026-12 matches the real final wheel (31.31% CAGR)."""
import numpy as np
import pandas as pd
import yfinance as yf
from statistics import NormalDist

norm = NormalDist()

y = yf.download(['QQQ', '^VXN', '^VIX', '^IRX'], start='1999-03-10', auto_adjust=True, progress=False)['Close']
y.index = y.index.tz_localize(None)
S = y['QQQ'].dropna()
iv = y['^VXN'].reindex(S.index)
iv = iv.fillna(y['^VIX'].reindex(S.index) * (iv / y['^VIX']).median()).ffill() / 100
r = (y['^IRX'].reindex(S.index).ffill() / 100).fillna(0.03)
T = 7 / 365


def bs(s, k, v, rr, right):
    d1 = (np.log(s / k) + (rr + v * v / 2) * T) / (v * np.sqrt(T)); d2 = d1 - v * np.sqrt(T)
    return k * np.exp(-rr * T) * norm.cdf(-d2) - s * norm.cdf(-d1) if right == 'P' else s * norm.cdf(d1) - k * np.exp(-rr * T) * norm.cdf(d2)


def sim(m, down_only, start, end=None, puts=None, lev=1.0):
    s, v, rr = S[start:end], iv[start:end] * m, r[start:end]
    cash, sh, opt, eq = 1.0, 0.0, None, []
    for i, d in enumerate(s.index):
        p = s.iloc[i]
        cash *= 1 + (rr.iloc[i] + (0.01 if cash < 0 else 0)) / 252     # margin at T-bill + 1%
        if opt and i >= opt[2]:                                  # expiry
            k, right, _, n = opt
            if right == 'P' and p < k: cash -= k * n; sh = n
            if right == 'C' and p > k: cash += k * sh; sh = 0
            opt = None
        if opt is None and i + 5 < len(s) and (sh > 0 or puts is None or puts.get(d, False)):
            sv, ri = v.iloc[i], rr.iloc[i]
            if sh == 0:
                k = p * np.exp(-norm.inv_cdf(0.80) * sv * np.sqrt(T) + (ri + sv * sv / 2) * T)
                n = lev * cash / k; cash += bs(p, k, sv, ri, 'P') * n; opt = (k, 'P', i + 5, n)
            elif not down_only or p < s.iloc[i - 1]:
                k = p * np.exp((ri + sv * sv / 2) * T); cash += bs(p, k, sv, ri, 'C') * sh; opt = (k, 'C', i + 5, sh)
        eq.append(cash + sh * p - (max(opt[0] - p, 0) * opt[3] if opt and opt[1] == 'P' else max(p - opt[0], 0) * sh if opt else 0))
    return pd.Series(eq, s.index)


def st(e):
    rt = e.pct_change().dropna(); yrs = (e.index[-1] - e.index[0]).days / 365.25
    return f"{((e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1) * 100:6.2f} / {rt.mean() / rt.std() * np.sqrt(252):.2f} / {(e / e.cummax() - 1).min() * 100:6.2f}"


cagr = lambda e: (e.iloc[-1] / e.iloc[0]) ** (365.25 / (e.index[-1] - e.index[0]).days) - 1
if __name__ == '__main__':
    for down_only in (False, True):
        lo, hi = 0.3, 2.0
        for _ in range(25):                                          # bisect m on 2020-03..2026 to the real 31.31%
            m = (lo + hi) / 2; lo, hi = (m, hi) if cagr(sim(m, down_only, '2020-03-02')) < .3131 else (lo, m)
        print(f"calls {'on down days' if down_only else 'every week'}: calibrated m = {m:.3f}  (cagr / sharpe / max dd)")
        for lab, a, b in (('2020-03..2026 (calibration)', '2020-03-02', None), ('1999-03..2026 all', '1999-03-10', None),
                          ('dot-com 2000-03..2002-10', '2000-03-10', '2002-10-09'), ('2000-03..2006-12 (crash + recovery)', '2000-03-10', '2006-12-31'),
                          ('GFC 2007-10..2009-03', '2007-10-31', '2009-03-09'), ('2007-10..2012-12', '2007-10-31', '2012-12-31'),
                          ('2003..2019', '2003-01-01', '2019-12-31'), ('2022', '2022-01-01', '2022-12-31')):
            e = sim(m, down_only, a, b); h = S[a:b]
            print(f"  {lab:36s} wheel {st(e)}  | QQQ {st(h)}")
        for mm in (0.8, 1.0):
            print(f"  m = {mm}: 1999-03..2026 wheel {st(sim(mm, down_only, '1999-03-10'))}")

    # weekly Heikin Ashi put gate (wheel_ha.py part 3): puts only when the weekly HA is red, levered lev x cash, calibrated m
    from engine import indicators as ind
    q = yf.download('QQQ', start='1999-03-10', auto_adjust=True, progress=False).droplevel(1, axis=1)
    q.index = q.index.tz_localize(None)
    print(f"\nweekly HA put gate, calls on down days, m = {m:.3f}  (cagr / sharpe / max dd)")
    for n in (None, 4, 6):
        g = None if n is None else (ind.weekly_ha(q.Open, q.High, q.Low, q.Close, n) <= 0).reindex(S.index, fill_value=False)
        for lev in (1.0, 1.5):
            print(f"  {'no gate' if n is None else f'HA w{n} red'}, lev {lev}:")
            for lab, a, b in (('1999-03..2026', '1999-03-10', None), ('dot-com 2000-03..2002-10', '2000-03-10', '2002-10-09'),
                              ('GFC 2007-10..2009-03', '2007-10-31', '2009-03-09'), ('2003..2019', '2003-01-01', '2019-12-31'),
                              ('2020-03..2026', '2020-03-02', None)):
                print(f"    {lab:28s} {st(sim(m, True, a, b, g, lev))}")
