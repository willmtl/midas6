"""Short interest on the buyback day trade (user 2026-12-26: "go also run the heavily shorted filter on buyback"). Per name,
% shorted = FINRA short interest (latest settlement published >= 8 business days before the trade day, within 25 days) x prior
close / market cap at filing (buyback_authsize_rows.csv). stock_short_interest.md: the most-shorted fifth of stocks (>= 7.6%) lags by
-0.70% over 20 sessions, but buyback events with % shorted >= median did better (+0.65 vs +0.17, p 0.04). Both directions tested on
the main strategy: buyback leg rebuilt from the kept events (as dcf_gate.py), shares leg untouched, overlay weights refit (main + VIX /
VIX3M gate, goal_round6 harness).
Usage: python -W ignore engine/experiments/swing_wheel/goal_short_buyback.py > engine/reports/goal_short_buyback.txt"""
import glob
rs = open('engine/experiments/swing_wheel/goal_rotation_shares.py').read()     # its exec chain reassigns src
exec(rs[rs.index('src = open'):rs.index('sec = pd.read_csv')])

E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc'])
spy = D_.bars('SPY'); spy.index = pd.to_datetime(spy.index).normalize()
E['td'] = ix[np.minimum(ix.searchsorted(E.filed) + 1, len(ix) - 1)]
E['raw'] = E.oc + (spy.close / spy.open - 1).reindex(E.td).values
E = E[E.td >= ix[0]].sort_values('td').reset_index(drop=True)

SI = pd.concat([pd.read_parquet(f, columns=['symbolCode', 'currentShortPositionQuantity']).assign(sd=pd.Timestamp(f[-18:-8]))
                for f in sorted(glob.glob('engine/.cache/finra/short_interest/*.parquet'))])
SI = SI.groupby(['symbolCode', 'sd'], as_index=False).currentShortPositionQuantity.sum()
SI['avail'] = SI.sd + pd.offsets.BDay(8)
SI = SI.rename(columns={'symbolCode': 'ticker', 'currentShortPositionQuantity': 'si'}).sort_values('avail')
E = pd.merge_asof(E, SI[['ticker', 'avail', 'si']], left_on='td', right_on='avail', by='ticker',
                  allow_exact_matches=False, tolerance=pd.Timedelta(days=25))


def prev_close(t, d):
    try: b = D_.bars(t)
    except Exception: return np.nan
    b.index = pd.to_datetime(b.index).normalize(); c = b.close[b.index < d]
    return float(c.iloc[-1]) if len(c) else np.nan


E['pct'] = E.si * [prev_close(t, d) for t, d in zip(E.ticker, E.td)] / E.mcap
E.loc[E.pct >= 1, 'pct'] = np.nan                                     # bad share count / ticker reuse
r = (E.raw - .001).to_numpy(); oos = (E.td >= '2024-01-01').to_numpy(); p = E.pct.to_numpy()
print(f"\n{len(E)} buyback events {E.td.min():%Y-%m-%d}..{E.td.max():%Y-%m-%d}; % shorted known {np.mean(~np.isnan(p)):.0%}, "
      f"quantiles 20/50/80 {np.round(np.nanquantile(p, [.2, .5, .8]) * 100, 2).tolist()}")
print("per-trade return (raw open->close - 10 bp): n, median, ex-top-5% median, win, median IS / OOS")
known = ~np.isnan(p)
for lbl, m in [("all", np.ones(len(r), bool)), ("% shorted unknown", ~known), ("< 2%", known & (p < .02)), ("2-5%", known & (p >= .02) & (p < .05)),
               ("5-7.6%", known & (p >= .05) & (p < .076)), (">= 7.6% (top fifth of stocks)", known & (p >= .076)), (">= 5%", known & (p >= .05))]:
    x = r[m]
    if len(x): print(f"  {lbl:30s} {len(x):4d} {np.median(x):+6.2%} {np.median(x[x < np.quantile(x, .95)]):+6.2%} {np.mean(x > 0):4.0%}"
                     f"  {np.median(r[m & ~oos]) if (m & ~oos).any() else np.nan:+6.2%} / {np.median(r[m & oos]) if (m & oos).any() else np.nan:+6.2%}")

j = list(O.columns).index('buyback'); vixm = np.where(ratio > 1.05, .5, 1.)[:, None]
O0, A0 = Ov.copy(), Av.copy()


def run(lbl, keep, size=None):
    global Ov, Av
    sz = np.ones(len(E)) if size is None else size
    k = pd.Series(keep, E.index)
    g = ((E.raw - .001) * sz)[k].groupby(E.td[k]).mean().reindex(ix).fillna(0)
    Ov, Av = O0.copy(), A0.copy(); Ov[:, j], Av[:, j] = g.to_numpy(), (g != 0).astype(float).to_numpy()
    show(lbl, Gv, vixm)


e0 = evp(np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44]), Gv, vixm); s0 = st(e0)
print(f"baseline main + VIX gate: {' '.join(f'{x:.3f}' for x in s0)}")
print(f"{'candidate':42s}| full CAGR Sharpe DD | IS CAGR Sharpe | OOS CAGR Sharpe | ex10 | goal | strict | boot | weights")
one = np.ones(len(E), bool)
run("all events, leg rebuilt (check)", one)
run("skip % shorted >= 7.6% (avoid filter)", ~(known & (p >= .076)))
run("skip % shorted < 2%", ~(known & (p < .02)))
run("only % shorted >= median", known & (p >= np.nanmedian(p)))
run("size x1.5 when % shorted >= 5%", one, np.where(known & (p >= .05), 1.5, 1.))
run("size x0.5 when % shorted < 2%", one, np.where(known & (p < .02), .5, 1.))
