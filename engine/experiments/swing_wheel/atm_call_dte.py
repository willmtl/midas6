"""Longer calls for the 4% pullback swing sleeve: expiration nearest 45 / 60 / 90 days (30-130 window, end-of-day chains
from fetch_chain_win.py), strike at the money or 10% in the money, liquid entries only (bid/ask < 5% of mid, shares
otherwise), sleeve weight 30 / 45 / 60%. Otherwise as atm_call_grid.py (delta-matched, ask in, bid out, mid marks,
pick on IS 2020-23 only: both CAGR and Sharpe above the 30% share mix; OOS 2024+ read once; monthly tails). 2026-12-24.
Run: deck-stack exec backend -- sh -c "PYTHONPATH=/app python engine/experiments/swing_wheel/atm_call_dte.py"
shortcut: all calls at the 16:15 end-of-day quote (no 15:50 window chains)."""
gs = open('engine/experiments/swing_wheel/atm_call_grid.py').read()   # not s: the grid's own exec rebinds s
exec(gs[gs.index('import itertools'):gs.index('@functools.lru_cache(None)\ndef call_path')])

@functools.lru_cache(None)
def call_path(tk, d_in, d_out, mny, dte, liq):
    c = D.chain_win(tk, f'{d_in:%Y-%m-%d}', f'{d_out:%Y-%m-%d}'); b = bars(tk)
    if c.empty or d_in not in b.index:
        return None
    c = c[(c.right == 'C') & (c.bid > 0) & (c.ask > 0)]
    S0 = b.close[d_in]; c0 = c[(c.date == d_in) & (c.expiration - d_in).dt.days.between(30, 130)]
    if c0.empty:
        return None
    e = c0.expiration.iloc[((c0.expiration - d_in).dt.days - dte).abs().argmin()]
    c0 = c0[c0.expiration == e]; k0 = c0.iloc[(c0.strike - S0 * (1 - mny)).abs().argmin()]
    q = c[(c.expiration == e) & (c.strike == k0.strike)].set_index('date')
    mid = (k0.bid + k0.ask) / 2
    if (liq and (k0.ask - k0.bid) / mid > .05) or d_out not in q.index:
        return None
    T_ = (e - d_in).days / 365
    dl = float(bs_delta(S0, k0.strike, T_, implied_vol(mid, S0, k0.strike, T_, 'C', .045), 'C', .045))
    if not .2 < dl <= 1:
        return None
    idx = sess[sess.get_loc(d_in):sess.get_loc(d_out) + 1]
    v = [q.bid[d] if d == d_out else (q.bid[d] + q.ask[d]) / 2 if d in q.index else np.nan for d in idx]
    return np.r_[k0.ask, pd.Series(v).ffill().values] / S0 / dl

g = gs[gs.index('def sleeve'):].replace('itertools.product((0, .05, .10), (45, 60), (False, True))',
                                      'itertools.product((0, .10), (45, 60, 90), (True,))')
exec(g)
