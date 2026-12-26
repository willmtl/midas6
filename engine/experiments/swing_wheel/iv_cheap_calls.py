"""Calls only when options are cheap (user 2026-12-26: "Buying when options are cheap. Low implied volatility before an expected
big move ... lets try to do that with our techniques").
Same legs and call mechanics as call_leverage.py (shares leg, BTC sleeve gated / sleeve / capitulation on IBIT calls). Each trade
(shares leg) or position episode (BTC legs) is decided once at entry: calls if options are cheap, else shares as now.
Cheap, fixed before the run (no fitting): 30d ATM call IV / 20d realized vol < 1, IV rank < 30% (vs the prior 252 sessions, at
least 60 observations), or both. IV from the cached chains (15:50 where cached, else 16:15 EOD), expiry nearest 30 DTE (20-60).
shortcut: IBIT IV rank uses the history since its options listed (2024-11-19), so the first 60 sessions have no rank.
Usage: python -m engine.experiments.swing_wheel.iv_cheap_calls [variant indexes 0-8] > engine/reports/iv_cheap_calls.txt"""
src = open('engine/experiments/swing_wheel/call_leverage.py').read()
exec(src[:src.index('print(f"\\nrow')])


@functools.lru_cache(None)
def atm_iv(tk, d):
    c, S = chain(tk, d), bars(tk).close.get(d)
    if c is None or S is None:
        return np.nan
    ex = c.index.get_level_values(0).unique(); dte = np.asarray((ex - d).days); ok = ex[(dte >= 20) & (dte <= 60)]
    if not len(ok):
        return np.nan
    e = ok[np.argmin(np.abs(np.asarray((ok - d).days) - 30))]; g = c.loc[e]; k = g.index[np.argmin(np.abs(g.index - S))]
    return float(implied_vol(g.mid[k], S, k, (e - d).days / 365, 'C', R))


def cheap(tk, d):
    b = bars(tk); h = b.index[b.index <= d][-253:]
    iv = atm_iv(tk, d); rv = np.log(b.adj_close[h[-21:]]).diff().std() * 252 ** .5
    past = np.array([atm_iv(tk, t) for t in h[:-1]]); past = past[~np.isnan(past)]
    ivr = (past < iv).mean() if len(past) >= 60 and not np.isnan(iv) else np.nan
    return iv / rv, ivr


RULES = {'IV/RV < 1': lambda x: x[0] < 1, 'IV rank < 30%': lambda x: x[1] < .3, 'IV rank < 20%': lambda x: x[1] < .2,
         'IV rank < 10%': lambda x: x[1] < .1, 'both': lambda x: x[0] < 1 and x[1] < .3}
CH = {i: cheap(r.t, r.d_in) for i, r in TK.iterrows()}
print("shares leg trades with each rule (of %d): " % len(TK) + ", ".join(f"{n} {sum(f(x) for x in CH.values())}" for n, f in RULES.items()))


def btc_hybrid(c, rule, dl, lo, hi):
    px = ib.reindex(dib); pos = B['pos ' + c].shift(-1).reindex(dib).fillna(0); U = pos / px
    pnl, cap = (U.shift() * px.diff()).fillna(0), pos.copy()
    on = pos > 0; starts = dib[on & ~on.shift(fill_value=False)]; n = 0
    for s in starts:
        if not rule(cheap('IBIT', s)):
            continue
        after = dib[(dib > s) & ~on.reindex(dib).to_numpy()]
        blk = U[s:after[0]] if len(after) else U[s:]
        x = run('IBIT', blk, dl, lo, hi)
        if x is None:
            continue
        pnl[blk.index], cap[blk.index] = x.call, x.cap; n += 1
    o = pnl.reindex(ix).fillna(0) - cap.shift().reindex(ix).fillna(0) * bill
    m = ix >= T0
    return np.where(m, o, LONG[c]), np.where(m, cap.shift().reindex(ix).fillna(0), A[c]), n, len(starts)


print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
show("main mix (shares, BTC)", W31)
for c in BTC:
    o, a = btc_calls(c, 0, 0, 0, shares=True); O[c], A[c] = o, a
Ov, Av = O.to_numpy(), A.to_numpy()
show("BTC legs as IBIT shares from IBIT options", W31)
O1, A1 = O.copy(), A.copy()

for dl, lo, hi in [VARS[int(a)] for a in sys.argv[1:]] or VARS[::3]:
    Mc, Cc, Rt = shares_calls(dl, lo, hi)
    print(f"\n== delta {dl:.2f}, {lo}-{hi} DTE: {len(Rt)} of {len(TK)} shares-leg trades priced")
    for name, f in RULES.items():
        sel = [i for i in Rt.i if f(CH[i])]; g = Rt[Rt.i.isin(sel)]
        print(f" -- {name}: shares leg {len(g)} trades on calls")
        for per, sl in (('IS 2020-23', slice(None, '2023-12-31')), ('OOS 2024+', slice('2024-01-01', None))):
            h = g.loc[sl]
            if len(h):
                print(f"    {per} n {len(h):3d} | shares {tails(h.stock)} | calls {tails(h.call)}")
        O, A = O1.copy(), A1.copy(); Mh, Ch = Mk_.copy(), CAP0.copy(); Mh[sel], Ch[sel] = Mc[sel], Cc[sel]
        A['shares'] = Ch.sum(0) / 20; O['shares'] = Mh.sum(0) * .5 - A['shares'] * bill
        for c in BTC:
            o, a, n, nt = btc_hybrid(c, f, dl, lo, hi); O[c], A[c] = o, a
            print(f"    {c}: {n} of {nt} IBIT episodes on calls, 2024+ sum {pd.Series(o, ix)[ix >= T0].sum():+.1%} "
                  f"vs IBIT shares {O1[c][ix >= T0].sum():+.1%}")
        Ov, Av = O.to_numpy(), A.to_numpy()
        show("  same weights", W31)
        show("  refit, weights <= 3", fitw(3.))
