"""Shares leg as short puts, inside the main strategy (follow-up to shares_put.py, user 2026-12-26: "sell put on those instead").
Only the trades whose name has an EOD chain (78 of 126) can be compared, so both versions use those trades only:
  shares  = the shares leg's daily stream on those trades (as mix_sweep);
  put 0.5 / put 0.3 = cash-secured put sold at the bid on the entry day, marked at the mid daily, held to expiry (intrinsic);
  per $1 of collateral (strike), collateral earns bills (so the excess stream is the put P&L alone); activity = open puts / 20.
Rest of the main weights fixed; only this leg's weight is picked on IS (0-200% by 4%): max IS CAGR with IS Sharpe >= main.
Overlays cut pro rata when use > equity on any day.
Weight picker dropped: on 78 trades no version reaches the main IS Sharpe, so a weight grid is printed.
Usage: python -W ignore engine/experiments/swing_wheel/shares_put_mix.py > engine/reports/shares_put_mix.txt"""
src = open('engine/experiments/swing_wheel/mix_sweep.py').read()
exec(src[:src.index('print(f"overlay activity')])
s2 = open('engine/experiments/swing_wheel/swing_options_l12.py').read()
exec(s2[:s2.index('def trades')])
s3 = open('engine/experiments/swing_wheel/shares_put.py').read()
exec(s3[s3.index('from math'):s3.index('TK = ')])
W0 = np.array([.72, .22, 0, .04, 0, 0, .18, .20, .44]); j = list(O.columns).index('shares')
TK = TT[k].reset_index(drop=True); bv = bill.reindex(ix).fillna(0).to_numpy()
keep, PP, PA = [], {.5: np.zeros(len(ix)), .3: np.zeros(len(ix))}, {.5: np.zeros(len(ix)), .3: np.zeros(len(ix))}
for i, x in TK.iterrows():
    b = bars(x.t)
    if b is None or x.d_in not in b.index: continue
    S0 = float(b.close[x.d_in]); ps = {dl: sell(x.t, x.d_in, S0, dl) for dl in PP}
    if any(p is None or p.expiration > b.index[-1] for p in ps.values()): continue
    keep.append(i)
    for dl, p in ps.items():
        days = ix[(ix >= x.d_in) & (ix <= p.expiration)]
        mk = np.array([value(x.t, d, p, 'mid', float(b.close[b.index <= d].iloc[-1])) for d in days])
        mk[-1] = max(0, p.strike - float(b.close[b.index <= days[-1]].iloc[-1]))
        pnl = -np.diff(np.r_[p.bid, mk]) / p.strike; pnl[-1] -= .65 / 100 / p.strike
        i0 = ix.get_loc(days[0]); PP[dl][i0:i0 + len(days)] += pnl / 20; PA[dl][i0:i0 + len(days)] += 1 / 20
print(f"trades compared: {len(keep)} of {len(TK)}")
no = (Mk[keep] != 0).sum(0) / 20
V = {'shares (same trades)': (Mk[keep].sum(0) * .5 - no * bv, np.minimum(no, 1))}
for dl in PP: V[f'put {dl} delta'] = (PP[dl], PA[dl])
sha = lambda e: e.mean() / e.std() * 252 ** .5


def ev5(x, o, a, cost=2e-4):
    Oc, Ac = Ov.copy(), Av.copy(); Oc[:, j], Ac[:, j] = o, a; w = W0.copy(); w[j] = x
    u = Ac @ w; kk = np.minimum(1, 1 / np.maximum(u, 1e-9)); s = np.clip(1 - u, 0, 1)
    return kk * (Oc @ w) + s * Gv - np.abs(np.diff(s, prepend=s[0])) * cost, u


e0 = ev(W0); t0 = sha(e0[IS]); print(f"main IS Sharpe {t0:.2f}")
print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
row("main strategy (all 126 trades)", pd.Series(e0, ix))
print("\ngrid (none reaches the main's IS Sharpe on 78 trades): weight -> IS CAGR / Sharpe | OOS CAGR / Sharpe | max use")
oos = ~IS & (ix >= '2024')
for nm, (o, a) in V.items():
    print(f"  {nm}")
    for x in (0, .4, .72, 1.0, 1.4, 2.0):
        e, u = ev5(x, o, a)
        print(f"    {x:4.0%} ({x / 20:.1%}/trade): {np.exp(ocg(e[IS]) * 252 / IS.sum()) - 1:6.1%} / {sha(e[IS]):.2f} | "
              f"{np.prod(1 + e[oos] + bv[oos]) ** (252 / oos.sum()) - 1:6.1%} / {sha(e[oos]):.2f} | {u.max():.0%}")
