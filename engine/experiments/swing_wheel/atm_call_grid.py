"""Ways to use calls in the 4% pullback swing sleeve so the whole mix beats the share sleeve on CAGR and Sharpe
(follow-up of atm_call_mix.py, 2026-12-24). Grid: strike at the money / 5% / 10% in the money, expiration nearest 45 or
60 days (30-60 cached), calls only when the entry bid/ask < 5% of mid (shares otherwise) or always, sleeve weight 30 /
45 / 60% (the calls' freed capital lets the sleeve grow; shares at the same weights as the fair comparison). Size:
delta-matched (100 / entry delta calls per 100 shares, Black-Scholes delta from the mid IV). Ask in, bid out, mid marks.
Pick on IS 2020-23 only (both CAGR and Sharpe above the 30% share mix), read OOS 2024+ once; monthly tails.
Run: deck-stack exec backend -- sh -c "PYTHONPATH=/app python engine/experiments/swing_wheel/atm_call_grid.py"
"""
import itertools, functools
s = open('engine/experiments/swing_wheel/atm_call_mix.py').read()
exec(s[s.index('import types'):s.index('def call_path')])   # stack/sleeve context, chain(), bars(), quote()
from engine.vol import implied_vol, bs_delta
chain = functools.lru_cache(None)(chain)
IS, OOS = slice(None, '2023-12-31'), slice('2024-01-01', None)

@functools.lru_cache(None)
def call_path(tk, d_in, d_out, mny, dte, liq):   # value per session of delta-matched calls / entry notional, or None
    c0, _ = chain(tk, d_in); b = bars(tk)
    if c0 is None or d_in not in b.index:
        return None
    S0 = b.close[d_in]; c0 = c0[(c0.right == 'C') & (c0.bid > 0) & (c0.ask > 0)]
    c0 = c0[(c0.expiration - d_in).dt.days.between(30, 60)]
    if c0.empty:
        return None
    e = c0.expiration.iloc[((c0.expiration - d_in).dt.days - dte).abs().argmin()]
    c0 = c0[c0.expiration == e]; k0 = c0.iloc[(c0.strike - S0 * (1 - mny)).abs().argmin()]
    mid = (k0.bid + k0.ask) / 2
    if (liq and (k0.ask - k0.bid) / mid > .05) or quote(tk, d_out, e, k0.strike) is None:
        return None
    T_ = (e - d_in).days / 365
    dl = float(bs_delta(S0, k0.strike, T_, implied_vol(mid, S0, k0.strike, T_, 'C', .045), 'C', .045))
    if not .2 < dl <= 1:
        return None
    idx = sess[sess.get_loc(d_in):sess.get_loc(d_out) + 1]; v = []
    for d in idx:
        q = quote(tk, d, e, k0.strike)
        v.append(np.nan if q is None else q.bid if d == d_out else (q.bid + q.ask) / 2)
    return np.r_[k0.ask, pd.Series(v).ffill().values] / S0 / dl

def sleeve(g, S, opt):   # opt = (mny, dte, liq) or None for shares
    Rc, Nc, busy, nc = pd.Series(0.0, sess), pd.Series(0.0, sess), [], 0
    for _, x in g.iterrows():
        busy = [d for d in busy if d >= x.d_in]
        if len(busy) >= S: continue
        busy.append(x.d_out); p = np.array(x.path.split(), float); p[-1] = 1 + x.r
        i = sess.get_loc(x.d_in); idx = sess[i:i + len(p)]
        v = call_path(x.t, x.d_in, x.d_out, *opt) if opt else None
        if v is None:
            v = np.r_[1.0, p * (1 - COST)]; v[-1] *= 1 - COST
            Rc[idx] += (v[1:len(idx) + 1] / v[:len(idx)] - 1) / S; Nc[idx] += 1 / S
        else:
            nc += 1; Rc[idx] += np.diff(v)[:len(idx)] / S; Nc[idx] += v[:len(idx)] / S
    return Rc, Nc, nc

sh = lambda r: r.mean() / r.std() * 252 ** .5
cg = lambda r: ((1 + r).prod() ** (252 / len(r)) - 1) * 100
dd = lambda r: ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min() * 100
G = T[T.entry == 'pullback10']; base = None; rows, M = [], {}
for opt in [None] + list(itertools.product((0, .05, .10), (45, 60), (False, True))):
    Rc, Nc, nc = sleeve(G, 5, opt)
    for w in (.3, .45, .6):
        m = (1 - w * Nc - n2).clip(lower=0) * sr + w * Rc + rr
        key = ('shares' if opt is None else f'{int(opt[0]*100)}% ITM {opt[1]}d{" liq" if opt[2] else ""}', w); M[key] = m
        rows.append(dict(form=key[0], w=w, calls=nc, CAGR_IS=cg(m[IS]), Sh_IS=sh(m[IS]), DD_IS=dd(m[IS]),
                         CAGR_OOS=cg(m[OOS]), Sh_OOS=sh(m[OOS]), DD_OOS=dd(m[OOS]), Sh_all=sh(m), CAGR_all=cg(m)))
R = pd.DataFrame(rows); b0 = R[(R.form == 'shares') & (R.w == .3)].iloc[0]
R['IS_pass'] = (R.CAGR_IS > b0.CAGR_IS) & (R.Sh_IS > b0.Sh_IS)
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 200)
print(R.round(2).to_string(index=False))
P = R[R.IS_pass & (R.form != 'shares')].sort_values('Sh_IS', ascending=False)
print('\nIS picks (beat 30% shares on IS CAGR and Sharpe), best IS Sharpe first:'); print(P.head(8).round(2).to_string(index=False))
for _, x in P.head(3).iterrows():
    d = (M[(x.form, x.w)] - M[('shares', .3)]).groupby(sess.to_period('M')).sum() * 100
    for per, sl in (('IS', slice(None, '2023-12')), ('OOS', slice('2024-01', None))):
        y = d[sl].sort_values()
        print(f"{x.form} w{x.w} minus shares 30%, monthly {per}: sum {y.sum():+.1f}% ex top5 {y.iloc[:-5].sum():+.1f}% worst5 {y.iloc[:5].sum():+.1f}% up {(y > 0).mean():.0%}")
