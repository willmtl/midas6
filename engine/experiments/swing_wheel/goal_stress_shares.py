"""Borrow stress on the shares leg (4% rule; user 2026-12-26: "buy IWM or QQQ when the share of hard-to-borrow stocks is unusually
high and the index has dipped ... could work on the other 4% single stock"). Stress = share of liquid names with IBorrowDesk fee >= 5%
(reports/market_borrow_stress_rows.csv), z over 252 sessions, previous close. High = z above its in-sample (< 2024) 80th percentile;
dip = IWM 20-session return below its in-sample 33rd percentile. Same harness as goal_rotation_shares.py: filter / size the shares-leg
trades at entry, re-apply the 20-open cap, rebuild the leg, refit the overlay weights (main + VIX / VIX3M gate).
Usage: python -W ignore engine/experiments/swing_wheel/goal_stress_shares.py > engine/reports/goal_stress_shares.txt"""
rs = open('engine/experiments/swing_wheel/goal_rotation_shares.py').read()     # its exec chain reassigns src
exec(rs[rs.index('src = open'):rs.index('sec = pd.read_csv')])
exec(rs[rs.index('def leg('):rs.index('run("all trades, cap')])

h = pd.read_csv('engine/reports/market_borrow_stress_rows.csv', index_col=0, parse_dates=True).htb
z = ((h - h.rolling(252, 120).mean().shift(1)) / h.rolling(252, 120).std().shift(1)).reindex(ix).ffill()
iwm = D_.bars('IWM').adj_close.astype(float); iwm.index = pd.to_datetime(iwm.index).normalize(); iwm = iwm.reindex(ix).ffill()
d20 = iwm / iwm.shift(20) - 1
IS_ = ix < '2024-01-01'
hi_d = lag(z > z[IS_].quantile(.8)).astype(bool); dip_d = lag(d20 < d20[IS_].quantile(.33)).astype(bool)
TT = TT.reset_index(drop=True); d_in = pd.to_datetime(TT.d_in)
pos = np.clip(ix.searchsorted(d_in), 0, len(ix) - 1)
hi, dip = np.asarray(hi_d)[pos], np.asarray(dip_d)[pos]
r = TT.r.to_numpy(); oos = (d_in >= '2024-01-01').to_numpy()
print(f"\n{len(TT)} shares-leg trades; stress known {np.mean(~np.isnan(z.to_numpy()[pos])):.0%}; high-stress days {np.mean(hi_d):.0%} of sessions")
print("per-trade return by group: n, median, p10 / p90, win, median IS / OOS")
for lbl, m in [("all", np.ones(len(r), bool)), ("stress high", hi), ("stress not high", ~hi), ("IWM dip", dip),
               ("stress high + IWM dip", hi & dip), ("IWM dip, stress not high", dip & ~hi)]:
    x = r[m]
    if len(x): print(f"  {lbl:26s} {len(x):4d} {np.median(x):+6.1%} {np.quantile(x, .1):+6.1%} / {np.quantile(x, .9):+6.1%} {np.mean(x > 0):4.0%}"
                     f"  {np.median(r[m & ~oos]) if (m & ~oos).any() else np.nan:+6.1%} / {np.median(r[m & oos]) if (m & oos).any() else np.nan:+6.1%}")

j = list(O.columns).index('shares'); vixm = np.where(ratio > 1.05, .5, 1.)[:, None]
O0, A0 = Ov.copy(), Av.copy()
e0 = evp(np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44]), Gv, vixm); s0 = st(e0)
print(f"baseline main + VIX gate: {' '.join(f'{x:.3f}' for x in s0)}")
print(f"{'candidate':42s}| full CAGR Sharpe DD | IS CAGR Sharpe | OOS CAGR Sharpe | ex10 | goal | strict | boot | weights")
one = np.ones(len(TT), bool)
run("all trades (refit)", one)
run("skip entries when stress high", ~hi)
run("only entries when stress high", hi)
run("size x1.5 when stress high", one, np.where(hi, 1.5, 1.))
run("size x2 when stress high", one, np.where(hi, 2., 1.))
run("size x2 when stress high + IWM dip", one, np.where(hi & dip, 2., 1.))
run("size x0.5 when stress not high", one, np.where(hi, 1., .5))
run("size x1.5 on every trade (control)", one, np.full(len(TT), 1.5))
