"""Calls as leverage in the main mix (user 2026-12-25: "try again to use the call as leverage with the same amount or lower amount
invested but same results, on all our techniques even the btc ones").
atm_call_swap.py only tried at-the-money ~45 DTE calls. Here every stock-buying leg of the main mix (mix_sweep.py, max CAGR at IS
Sharpe >= 3.1) holds calls picked by delta (0.50 / 0.70 / 0.85) at ~45 / ~120 / ~365 DTE, sized to the same delta as the shares
(units / delta), bought at the ask, sold at the bid, marked at mid; rolled when DTE falls under a third of the target. The
premium is the only capital used, so the stack holds the rest (overlay activity = call value, not notional).
Legs: shares leg (pullback10 trades, cap 20; 15:50 chains where cached, else 16:15 EOD), BTC sleeve gated / BTC sleeve / BTC
capitulation on IBIT calls from their listing (2024-11-19; no BTC options before, those years stay as they were). Buyback (one-day, calls -31.6%
of premium at ask-bid, buyback_authsize_options.txt) and the noise band (noise_band_options.md) were already settled intraday.
Mix rows: same weights; refit on IS (weights <= 1); refit with weights up to 3 (exposure above equity through calls, capital <= 1).
shortcut: the shares leg's entry day keeps the share fill (pullback limit to close); calls bought at that day's 15:50 quote.
Expiries over 60 DTE come from chain_win (ThetaData 16:15 EOD, one window per trade / IBIT quarter); 60 DTE and under
from the 15:50 / EOD caches.
shortcut: r = 4% in the implied vol / delta; deep ITM quotes without time value get delta 1.
Usage: python -m engine.experiments.swing_wheel.call_leverage [variant indexes 0-8] > engine/reports/call_leverage.txt"""
import os, sys, functools
src = open('engine/experiments/swing_wheel/mix_sweep.py').read()
exec(src[:src.index('print(f"overlay activity')])
from engine.vol import bs_delta, implied_vol

K = 'engine/.cache/'; R = .04
VARS = [(dl, lo, hi) for dl in (.5, .7, .85) for lo, hi in ((30, 60), (90, 150), (250, 500))]


@functools.lru_cache(64)
def eody(tk, y):
    fs = [f'{K}chain_eod/{tk}/{y}{s}.parquet' for s in ('', '_dte800') if os.path.exists(f'{K}chain_eod/{tk}/{y}{s}.parquet')]
    if not fs:
        return {}
    c = pd.concat([pd.read_parquet(f, columns=['date', 'expiration', 'strike', 'right', 'bid', 'ask']) for f in fs])
    c = c[(c.right == 'C') & (c.bid > 0)].drop_duplicates(['date', 'expiration', 'strike'])
    return dict(tuple(c.groupby('date')))


WIN = {}                                                            # (tk, date) -> calls from chain_win (DTE <= 500), long expiries


def win(tk, a, b):                                                  # one ThetaData EOD window per trade (cached in chain_win/)
    c = D_.chain_win(tk, f'{a:%Y-%m-%d}', f'{b:%Y-%m-%d}', max_dte=500)
    for d, g in c[(c.right == 'C') & (c.bid > 0)].groupby('date'):
        WIN[(tk, d)] = g


@functools.lru_cache(4096)
def chain(tk, d, long=False):
    p = f'{K}chain_1550/{tk}/days/{d:%Y%m%d}.parquet'
    if long:
        c = WIN.get((tk, d))
    elif os.path.exists(p):
        c = pd.read_parquet(p); c = c[(c.right == 'C') & (c.bid > 0)]
    else:
        c = eody(tk, d.year).get(d)
    if c is None or c.empty:
        return None
    return c.assign(mid=(c.bid + c.ask) / 2).set_index(['expiration', 'strike'])[['bid', 'ask', 'mid']].sort_index()


@functools.lru_cache(None)
def bars(tk):
    b = D_.bars(tk, '2019-06-01', '2026-12-20'); b.index = pd.to_datetime(b.index).normalize(); return b


def delta(S, k, e, d, mid):
    T = (e - d).days / 365; v = implied_vol(mid, S, k, T, 'C', R)
    return np.where(np.isnan(v), (np.asarray(k) < S) * 1., bs_delta(S, k, T, np.nan_to_num(v, nan=.01), 'C', R))


def pick(c, S, d, dl, lo, hi):
    ex = c.index.get_level_values(0).unique(); dte = np.asarray((ex - d).days)
    ok = ex[(dte >= lo) & (dte <= hi)]
    if not len(ok):
        return None
    e = ok[np.argmin(np.abs(np.asarray((ok - d).days) - (lo + hi) / 2))]
    g = c.loc[e]; g = g[(g.index > .3 * S) & (g.index < 1.5 * S) & (g.ask < 2 * g.bid + .1)]
    if g.empty:
        return None
    dd = delta(S, g.index.to_numpy(), e, d, g.mid.to_numpy()); i = np.argmin(np.abs(dd - dl))
    return (e, g.index[i]) if abs(dd[i] - dl) < .1 else None


def run(tk, U, dl, lo, hi, strict=False):
    """U: underlying units per $1 held from each session's 15:50 to the next (0 = flat). Returns DataFrame(call pnl, stock pnl,
    call value at the close) per session; strict: None if the first entry can't be priced."""
    cl = bars(tk).close; q, con, m, dlt, prev_u, S0 = 0., None, 0., 1., 0., None; out = {}
    for d in U.index:
        S = cl.get(d); c = chain(tk, d, hi > 60)
        if S is None:
            return None
        pc = ps = 0.
        if S0 is not None:
            ps = prev_u * (S - S0)
        if con is not None:                                         # mark: quote if there, else delta-carried
            if c is not None and con in c.index:
                m1 = c.loc[con, 'mid']; dlt = float(delta(S, con[1], con[0], d, m1))
            else:
                m1 = max(m + dlt * (S - S0), 0.)
            pc += q * (m1 - m); m = m1
        u = U[d]
        roll = con is not None and (con[0] - d).days < lo / 3
        if con is not None and (u <= 0 or roll):                    # close at the bid
            hs = (c.loc[con, 'ask'] - c.loc[con, 'bid']) / 2 if c is not None and con in c.index else .02 * m
            pc -= q * hs; q, con = 0., None
        if u > 0:
            if con is None:
                if c is None or (pk := pick(c, S, d, dl, lo, hi)) is None:
                    if strict:
                        return None
                    u = 0.                                          # no quote to re-enter: flat until there is one
                else:
                    con = pk; m = c.loc[con, 'mid']; dlt = float(delta(S, con[1], con[0], d, m))
                    q = u / dlt; pc -= q * (c.loc[con, 'ask'] - m)
            elif u != prev_u and c is not None and con in c.index:  # size change: trade the difference at the same contract
                nq = u / dlt; pc -= abs(nq - q) * (c.loc[con, 'ask'] - c.loc[con, 'bid']) / 2; q = nq
        out[d] = (pc, ps, q * m); prev_u, S0 = u, S
    return pd.DataFrame(out, index=['call', 'stock', 'cap']).T


def tails(s):
    return (f"{s.sum():+7.1%} ex top5 {s.drop(s.nlargest(5).index).sum():+7.1%} worst5 {s.nsmallest(5).sum():+6.1%} "
            f"win {(s > 0).mean():.0%}")


# shares leg: per-trade call streams on the cap-20 trades
TK = TT[k].reset_index(drop=True); Mk_ = M[k]; pos_ix = {d: i for i, d in enumerate(ix)}
CAP0 = np.zeros_like(Mk_); CAP0[Mk_ != 0] = 1.                     # shares: whole notional every held day


def shares_calls(dl, lo, hi):
    Mc, Cc, rows = Mk_.copy(), CAP0.copy(), []
    for i, r in TK.iterrows():
        p = np.r_[1., np.array(r.path.split(), float)]; d = sess[sess >= r.d_in][:len(p)]
        if len(d) < 2:
            continue
        b = bars(r.t)
        if d[-1] not in b.index or d[0] not in b.index:
            continue
        adj = b.adj_close / b.close
        if abs(adj[d[-1]] / adj[d[0]] - 1) > .02:                  # split inside the trade: raw chain strikes break, keep shares
            continue
        U = pd.Series(p[1] / b.close[d[0]], d); U.iloc[-1] = 0.
        if hi > 60:
            win(r.t, d[0], d[-1])
        x = run(r.t, U, dl, lo, hi, strict=True)
        if x is None:
            continue
        pnl = x.call.copy(); pnl.iloc[0] += p[1] - 1                # entry day: the share fill to the close, then calls
        j = [pos_ix[t] for t in d if t in pos_ix]
        Mc[i] = 0; Mc[i, j] = .1 * pnl.reindex(ix[j]).values
        Cc[i] = 0; Cc[i, j] = np.r_[1., x.cap.shift().values[1:len(j)]]
        rows.append(dict(i=i, d0=r.d_in, stock=p[-1] - 1, call=pnl.sum(), capm=x.cap.iloc[0]))
    return Mc, Cc, pd.DataFrame(rows, columns=['i', 'd0', 'stock', 'call', 'capm']).set_index('d0').sort_index()


# BTC legs on IBIT from its first full chain day
ib = bars('IBIT').close
T0 = next(d for d in ix[ix >= '2024-01-12'] if chain('IBIT', d) is not None)  # first day with IBIT call quotes (listed 2024-11-19)
dib = ix[(ix >= T0) & ix.isin(ib.index)]


def btc_calls(c, dl, lo, hi, shares=False):
    pos = B['pos ' + c].shift(-1).reindex(dib).fillna(0)           # position for the next session, known at this close
    U = pos / ib.reindex(dib)
    if shares:
        x = pd.DataFrame({'call': (U.shift() * ib.reindex(dib).diff()).fillna(0), 'cap': pos})
    else:
        if hi > 60:
            for a in pd.date_range(dib[0], dib[-1] + pd.offsets.QuarterEnd(), freq='QE'):
                win('IBIT', max(a - pd.offsets.QuarterBegin(startingMonth=1), dib[0]), min(a, dib[-1]))
        x = run('IBIT', U, dl, lo, hi)
    pnl = x.call.reindex(ix).fillna(0); cap = x.cap.shift().reindex(ix).fillna(0)
    m = ix >= T0
    return np.where(m, pnl - cap * bill, LONG[c]), np.where(m, cap, A[c])


BTC = ['btc sleeve gated', 'btc sleeve', 'btc capitulation']
W31 = np.array([.72 if c == 'shares' else {'buyback': .22, 'bull call': .04, 'btc sleeve gated': .18, 'btc sleeve': .20,
                'btc capitulation': .44}.get(c, 0.) for c in O.columns])
O0, A0 = O.copy(), A.copy()
obj = lambda e: ocg(e) if osh(e) * 252 ** .5 >= 3.1 else osh(e) - 1e3   # infeasible: climb Sharpe first


def fitw(wmax):
    def f2(w):
        best = obj(ev(w, m=IS))
        while True:
            moved = False
            for i in range(len(w)):
                for dd in (.02, -.02):
                    v = w.copy(); v[i] = min(max(v[i] + dd, 0), wmax)
                    if v[i] == w[i] or (Av[IS] @ v).max() > 1: continue
                    f = obj(ev(v, m=IS))
                    if f > best + 1e-9: w, best, moved = v, f, True
            if not moved: return w
    return max([f2(W31.copy()), f2(np.full(len(O.columns), .04))], key=lambda w: obj(ev(w, m=IS)))


def show(lbl, w):
    e = pd.Series(ev(w), ix); row(lbl, e)
    print(f"    weights: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w) if v > .005)
          + f" | stack weight mean {np.clip(1 - Av @ w, 0, 1).mean():.0%}; overlays' max capital use {(Av @ w).max():.0%}")


print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
show("main mix (shares, BTC)", W31)
for c in BTC:
    o, a = btc_calls(c, 0, 0, 0, shares=True); O[c], A[c] = o, a
Ov, Av = O.to_numpy(), A.to_numpy()
show("BTC legs as IBIT shares from 2024", W31)
O1, A1 = O.copy(), A.copy()

for dl, lo, hi in [VARS[int(a)] for a in sys.argv[1:]] or VARS:
    tag = f"delta {dl:.2f}, {lo}-{hi} DTE"
    Mc, Cc, Rt = shares_calls(dl, lo, hi)
    print(f"\n== {tag}")
    if Rt.empty:
        print("  shares leg: no trade priced"); continue
    print(f"  shares leg: {len(Rt)} of {len(TK)} trades on calls, median premium {Rt.capm.median():.0%} of notional")
    for per, sl in (('IS 2020-23', slice(None, '2023-12-31')), ('OOS 2024+', slice('2024-01-01', None))):
        g = Rt.loc[sl]
        if len(g):
            up, dn = g[g.stock > 0], g[g.stock <= 0]
            print(f"    {per} n {len(g):3d} | shares {tails(g.stock)} | calls {tails(g.call)} | capture up {up.call.sum() / up.stock.sum():.2f} "
                  f"down {dn.call.sum() / dn.stock.sum():.2f}")
    O, A = O1.copy(), A1.copy()
    A['shares'] = Cc.sum(0) / 20; O['shares'] = Mc.sum(0) * .5 - A['shares'] * bill
    for c in BTC:
        o, a = btc_calls(c, dl, lo, hi); O[c], A[c] = o, a
        ocal, osh_ = pd.Series(o, ix)[ix >= T0], O1[c][ix >= T0]
        print(f"  {c} 2024+: IBIT shares sum {osh_.sum():+.1%} vs calls {ocal.sum():+.1%}; mean capital {pd.Series(a, ix)[ix >= T0].mean():.2f} "
              f"vs {A1[c][ix >= T0].mean():.2f}")
    Ov, Av = O.to_numpy(), A.to_numpy()
    show("  same weights, calls", W31)
    show("  refit, weights <= 1", fitw(1.))
    show("  refit, weights <= 3", fitw(3.))
