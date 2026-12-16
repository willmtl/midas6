"""Two four-leg QQQ option books (user ideas #5 and #8, 2026-12-16), standalone, EOD closing quotes, sell at the bid and
buy at the ask on every leg (both ends). P&L in % of QQQ spot per one-lot; Sharpe = mean / sd x sqrt(trades per year).
IS <= 2023, OOS 2024+. Gross = the same trades at mid.
  volgap  QQQ vs SPY implied-vol gap. Daily ATM ~30 DTE IV (mean of ATM call and put mid IV) for both;
          gap = (IVq - IVs) - (RV20q - RV20s); z vs its prior 252-session mean/sd (>= 126). z > thr: short a QQQ iron fly
          (ATM straddle, wings +-5%) and long a SPY iron fly in the same expiration, SPY one-lots = QQQ fly vega / SPY fly
          vega (BS vega from mid IV). Held to the expiry close (intrinsic) or closed after 10 sessions at bid/ask.
          One trade at a time; thr -inf = every day (control).
  ddiag   QQQ double diagonal in a quiet range (20d RV below its 1-year median and |20d return| < 3%): short 0.20-delta
          put and call ~8 DTE, long 0.10-delta put and call in the expiration ~14 days later; all four legs closed the
          session before the near expiry. Control: iron condor with the same four strikes all in the near expiration,
          same exit day. Also run on every day (no quiet filter).
  deck-stack exec backend -- python -m engine.experiments.wheel_ten2_options volgap|ddiag"""
import dataclasses, sys
import numpy as np
import pandas as pd
from engine import vol
from engine.backtest import Backtest, pick
from engine.config import Config

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
Q, P = bt.t['QQQ'], bt.t['SPY']
sess = pd.DatetimeIndex([d for d in bt.sessions if d in Q.close.index and d in P.close.index])


def leg(t, d, right, k, exp):
    """(bid, ask) of one contract at d's close from the raw chain (bid 0 kept); None if not listed."""
    g = t.chain.get(d)
    if g is None:
        return None
    m = g[(g.right == right) & (g.strike == k) & (g.expiration == exp)]
    return (m.bid.iloc[0], m.ask.iloc[0]) if len(m) else None


def vega(S, K, T, iv):
    d1 = (np.log(S / K) + iv * iv * T / 2) / (iv * np.sqrt(T))
    return S * np.exp(-d1 * d1 / 2) / np.sqrt(2 * np.pi) * np.sqrt(T)


def atm(t, d, exp=None, dte=30):
    """ATM straddle at d: (expiration, strike, mid IV, call row, put row) nearest dte (or in exp)."""
    c, p = (t.surface(d, r, bt.rate[d]) for r in 'CP')
    if c is None or p is None:
        return None
    if exp is None:
        e = c.expiration.unique()
        exp = e[np.abs((pd.DatetimeIndex(e) - d).days - dte).argmin()]
    m = c[c.expiration == exp].merge(p[p.expiration == exp], on='strike', suffixes=('c', 'p'))
    if m.empty:
        return None
    r = m.iloc[(m.strike - m.spotc).abs().argmin()]
    return exp, r.strike, (r.ivc + r.ivp) / 2, r


def fly(t, d, exp, k, w):
    """Iron fly legs [(right, strike, sign)] with sign -1 short (ATM) / +1 long (wings at k*(1 -+ w) nearest listed)."""
    g = t.chain.get(d)
    g = g[g.expiration == exp]
    lo = g[g.right == 'P'].strike; hi = g[g.right == 'C'].strike
    kp, kc = lo.iloc[(lo - k * (1 - w)).abs().argmin()], hi.iloc[(hi - k * (1 + w)).abs().argmin()]
    return [('C', k, -1), ('P', k, -1), ('P', kp, 1), ('C', kc, 1)]


def cost(t, d, legs, exp, n=1.0, open_=True):
    """Cash flow (per share) to open (open_) or close the legs x n at d's close: (bid/ask, mid); None if a leg is missing."""
    cf = mid = 0.0
    for r, k, s in legs:
        q = leg(t, d, r, k, exp)
        if q is None:
            return None
        b, a = q; s = s if open_ else -s                      # s +1 = buying now
        cf += -a if s > 0 else b; mid += -s * (a + b) / 2
    return cf * n, mid * n


def settle(t, d, legs, exp, n=1.0):
    S = t.close[d]
    return n * sum(s * (max(S - k, 0) if r == 'C' else max(k - S, 0)) for r, k, s in legs)


def summ(df, col):
    out = {}
    for h, x in (('all', df), ('IS', df[:'2023-12-31']), ('OOS', df['2024-01-01':])):
        v = x[col].dropna()
        yrs = max((x.index[-1] - x.index[0]).days / 365.25, 0.5) if len(x) else np.nan
        out[h] = dict(n=len(v), mean=v.mean(), t=v.mean() / v.std() * np.sqrt(len(v)) if len(v) > 1 else np.nan,
                      win=(v > 0).mean(), sharpe=v.mean() / v.std() * np.sqrt(len(v) / yrs) if len(v) > 1 else np.nan)
    return pd.DataFrame(out).T


def volgap(w=0.05, hold=None):
    iv = {}
    for d in sess:
        a, b = atm(Q, d), None
        if a is not None:
            b = atm(P, d, a[0]) or atm(P, d)
        if a is not None and b is not None:
            iv[d] = (a[2], b[2])
    iv = pd.DataFrame(iv, index=['q', 's']).T
    rq, rs = (vol.rv(t.close.reindex(sess)) for t in (Q, P))
    gap = (iv.q - iv.s) - (rq - rs).reindex(iv.index)
    z = (gap - gap.rolling(252, min_periods=126).mean().shift()) / gap.rolling(252, min_periods=126).std().shift()
    res = {}
    for thr in (-np.inf, 0.0, 1.0, 1.5, 2.0):
        rows, busy = [], None
        for d in z.index[z > thr]:
            if busy is not None and d <= busy:
                continue
            a = atm(Q, d)
            b = atm(P, d, a[0]) if a else None
            if a is None or b is None or a[0] > sess[-1]:
                continue
            exp = a[0]; xs = sess[sess <= exp][-1]
            if hold:
                xs = min(xs, sess[min(sess.get_loc(d) + hold, len(sess) - 1)])
            lq, ls = fly(Q, d, exp, a[1], w), fly(P, d, exp, b[1], w)
            ls = [(r, k, -s) for r, k, s in ls]                    # long SPY fly
            vq = vega(Q.close[d], a[1], a[3].Tc, a[2]); vs = vega(P.close[d], b[1], b[3].Tc, b[2])
            n = vq / vs                                             # straddle vega ~ fly vega: wings small at +-5%
            oq, os_ = cost(Q, d, lq, exp), cost(P, d, ls, exp, n)
            if oq is None or os_ is None:
                continue
            if xs == sess[sess <= exp][-1]:                        # expiry close: intrinsic
                cq = settle(Q, xs, lq, exp); cs = settle(P, xs, ls, exp, n); cq, cs = (cq, cq), (cs, cs)
            else:
                cq, cs = cost(Q, xs, lq, exp, 1, False), cost(P, xs, ls, exp, n, False)
                if cq is None or cs is None:
                    continue
            S = Q.close[d]
            rows.append(dict(d=d, z=z[d], ba=100 * (oq[0] + os_[0] + cq[0] + cs[0]) / S,
                             mid=100 * (oq[1] + os_[1] + cq[1] + cs[1]) / S,
                             qonly=100 * (oq[0] + cq[0]) / S))
            busy = xs
        df = pd.DataFrame(rows).set_index('d')
        for col in ('ba', 'mid', 'qonly'):
            res[(thr, col)] = summ(df, col)
    return pd.concat(res)


def ddiag(quiet_only=True):
    S = Q.close.reindex(sess)
    rv = vol.rv(S); r20 = S.pct_change(20)
    quiet = (rv < rv.rolling(252, min_periods=126).median()) & (r20.abs() < 0.03)
    rows, busy = [], None
    for d in sess[quiet.values] if quiet_only else sess:
        if busy is not None and d <= busy:
            continue
        sp, sc = (pick(Q.surface(d, r, bt.rate[d]), 0.20, 8, (0.12, 0.28), bt.cfg.costs) for r in 'PC')
        if sp is None or sc is None or sp.expiration != sc.expiration:
            continue
        ne = sp.expiration
        xi = np.searchsorted(sess, ne) - 1                     # the session before the near expiry
        if xi <= sess.get_loc(d) or xi >= len(sess) - 1:
            continue
        x = sess[xi]
        out = {}
        for r in 'PC':
            g = Q.surface(d, r, bt.rate[d])
            e = g.expiration.unique(); e = e[e > ne]
            if not len(e):
                break
            fe = e[np.abs((pd.DatetimeIndex(e) - ne).days - 14).argmin()]
            h = g[g.expiration == fe]
            out[r] = (fe, h.strike.iloc[(h.delta.abs() - 0.10).abs().argmin()])
        if len(out) < 2 or out['P'][0] != out['C'][0]:
            continue
        fe, kp, kc = out['P'][0], out['P'][1], out['C'][1]
        if kp >= sp.strike or kc <= sc.strike:
            continue
        res = {}
        for name, far in (('diag', fe), ('condor', ne)):
            legs = [('P', sp.strike, -1, ne), ('C', sc.strike, -1, ne), ('P', kp, 1, far), ('C', kc, 1, far)]
            o = c = (0.0, 0.0); ok = True
            for r, k, s, e in legs:
                a, b = cost(Q, d, [(r, k, s)], e), cost(Q, x, [(r, k, s)], e, 1, False)
                if a is None or b is None:
                    ok = False; break
                o = (o[0] + a[0], o[1] + a[1]); c = (c[0] + b[0], c[1] + b[1])
            res[name] = (100 * (o[0] + c[0]) / S[d], 100 * (o[1] + c[1]) / S[d]) if ok else (np.nan, np.nan)
        rows.append(dict(d=d, diag=res['diag'][0], diag_mid=res['diag'][1], condor=res['condor'][0],
                         condor_mid=res['condor'][1], diff=res['diag'][0] - res['condor'][0]))
        busy = x
    df = pd.DataFrame(rows).set_index('d')
    return pd.concat({c: summ(df, c) for c in ('diag', 'diag_mid', 'condor', 'condor_mid', 'diff')})


if __name__ == '__main__':
    pd.set_option('display.width', 200)
    if sys.argv[1] == 'volgap':
        print('hold to expiry\n', volgap().round(3).to_string(), flush=True)
        print('10-session exit\n', volgap(hold=10).round(3).to_string())
    else:
        print('quiet only\n', ddiag().round(3).to_string(), flush=True)
        print('every day\n', ddiag(False).round(3).to_string())
