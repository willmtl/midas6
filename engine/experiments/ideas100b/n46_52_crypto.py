"""New ideas 46, 47, 49, 50, 52 (crypto, engine/reports/new_ideas_2026-12-26.md), 2026-12-26; 48 is BLOCKED (no IBIT
shares-outstanding history). Harness mixh.py + xh.py; BTC sleeve legs from engine/.cache/btc_legs.parquet (btc_mix58.py).
46 Binance "Will List" announcements per month (binance_listings); month count above its trailing 36-month 90th percentile
   (froth) -> BTC next 30/90 days from the month-end close; sleeve off the next month (and next 3 months).
47 IBIT 0.20-delta weekly covered call on the sleeve: each Friday the leg is held, sell the call nearest 0.20 delta (Black-
   Scholes on the 15:50 mid, chain_1550) at the bid, expiry 5-9 days out; settle at intrinsic on the expiry close, or buy back
   at the 15:50 ask on the first session the leg is flat. P&L per $1 of IBIT x the leg position, booked on the close day.
49 hour-of-day execution of sleeve entries (and exits) vs the modeled UTC-close fill, crypto1h; offset picked IS, tested OOS.
50 miner basket (MARA, RIOT, CLSK) 5-day return minus BTC's (BTC at the US close from crypto1h) -> BTC next 5 sessions by IS
   tercile; sleeve off in the worst IS tercile.
52 CPI days (econ events, 12:30/13:30 UTC release): BTC realized day move vs the DVOL-implied day move per event; sleeve on
   CPI sessions vs others; pause the sleeve on CPI sessions (schedule known ahead, so no lag)."""
exec(open('engine/experiments/ideas100b/mixh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
w0 = main()
SL, SP = B['btc sleeve'], B['pos btc sleeve']
per1 = lambda k='btc sleeve': B[k] / B['pos ' + k].where(B['pos ' + k] > 0)


def sleeve_by(lbl, t_ix, cuts=(('IS', IS), ('OOS', ~IS))):
    print(f"  {lbl}: BTC sleeve leg on held sessions, by group (daily bp, Sharpe)")
    for nm, m in cuts:
        z = pd.DataFrame({'t': t_ix[m], 'r': per1()[m]}).dropna()
        print(f"    {nm:3s} " + " | ".join(f"{k} n {len(g):4d} mean {g.r.mean() * 1e4:6.1f} med {g.r.median() * 1e4:6.1f} "
                                          f"Sharpe {g.r.mean() / g.r.std() * 252 ** .5:5.2f}" for k, g in z.groupby('t')))


h1 = pd.read_parquet(sorted(_g.glob('engine/.cache/crypto1h/BTC-USD.CC_*.parquet'))[-1])
_t = pd.to_datetime(h1.dt); _t = _t.dt.tz_convert(None) if _t.dt.tz is not None else _t
hop = pd.Series(h1.open.astype(float).to_numpy(), _t.to_numpy()).sort_index(); hop = hop[~hop.index.duplicated()]   # price at the hour
print(f"\ncrypto1h BTC: {hop.index[0]} .. {hop.index[-1]}")
br = btc.reindex(btc.index.union(ix)).ffill().reindex(ix).pct_change()
for _k in (0, 1):
    print(f"  timing check: corr(sleeve per $1, BTC close-to-close on session date shifted {_k}) "
          f"{per1().corr(br.shift(_k)):.3f}")

# ---------------------------------------------------------------- 46
print("\n=== 46: Binance new-listing count as a froth gate ===")
L = pd.read_parquet('engine/.cache/binance_listings/listings.parquet')
L = L[L.title.str.contains('will list', case=False, na=False)]
mc = L.set_index(pd.to_datetime(L.release_time).dt.tz_convert(None)).title.resample('ME').count()
thr = mc.shift(1).rolling(36, min_periods=12).quantile(.9)
hot = (mc > thr) & thr.notna()
print(f"  'Will List' announcements: {len(L)}; monthly median {mc['2019':].median():.0f}, max {mc.max()} ({mc.idxmax():%Y-%m}); "
      f"hot months (above trailing 36-month 90th pct) {int(hot.sum())}")
y30, y90 = btc_fwd(30), btc_fwd(90)
me = lambda m: btc.index[btc.index <= m][-1] if (btc.index <= m).any() else None
for m in mc.index[hot.to_numpy()]:
    print(f"    {m:%Y-%m} count {mc[m]:3d} (thr {thr[m]:.1f}) | BTC next 30d {y30.get(me(m), np.nan) * 100:+6.1f}% | next 90d {y90.get(me(m), np.nan) * 100:+6.1f}%")
z = pd.DataFrame({'hot': hot, 'y30': [y30.get(me(m), np.nan) for m in mc.index], 'y90': [y90.get(me(m), np.nan) for m in mc.index]}, mc.index)['2019':]
for nm, m in (('2019-23', z.index < '2024'), ('2024+', z.index >= '2024')):
    for k, g in z[m].groupby('hot'):
        print(f"    {nm} {'hot ' if k else 'rest'} n {len(g):3d} | 30d med {g.y30.median() * 100:+5.1f}% hit {(g.y30 > 0).mean():.0%} | "
              f"90d med {g.y90.median() * 100:+5.1f}% hit {(g.y90 > 0).mean():.0%}")
hd = hot.astype(float); hd.index = hd.index + pd.Timedelta(days=1)                    # known at the month-end close
g1 = hd.reindex(pd.date_range('2019-01-01', '2027-01-31')).ffill().fillna(0)
g3 = hd.rolling(3, min_periods=1).max().reindex(pd.date_range('2019-01-01', '2027-01-31')).ffill().fillna(0)
btcgate("46 sleeve off the month after a hot listing month", 1 - pv(g1))
btcgate("46 sleeve off the 3 months after a hot listing month", 1 - pv(g3))

# ---------------------------------------------------------------- 47
print("\n=== 47: IBIT 0.20-delta weekly covered call on the BTC sleeve ===")
ch = P.load('IBIT', 'chain_1550'); ch = ch[ch.right == 'C'].copy()
ch['date'] = pd.to_datetime(ch.date).dt.normalize(); ch['expiration'] = pd.to_datetime(ch.expiration).dt.normalize()
cl = P.px('IBIT', 'close'); cl.index = pd.to_datetime(cl.index)
q = ch.set_index(['date', 'expiration', 'strike'])[['bid', 'ask']].sort_index()
q = q[~q.index.duplicated()]
e = ch[ch.date.dt.weekday == 4].copy(); e['dte'] = (e.expiration - e.date).dt.days
e = e[(e.dte >= 5) & (e.dte <= 9)]
e = e[e.dte == e.groupby('date').dte.transform(lambda x: x.iloc[(x - 7).abs().argmin()])]
e['S'] = cl.reindex(e.date).values; e['mid'] = (e.bid + e.ask) / 2
e = e[(e.mid > .02) & (e.bid > 0) & (e.strike > e.S) & (e.strike < 1.3 * e.S)].dropna(subset=['S'])
T = e.dte.values / 365; r = P.TB.reindex(e.date, method='ffill').fillna(0).values * 252
bsc = lambda S, K, T, v, r: P.bsp(S, K, T, v, r)[0] + S - K * np.exp(-r * T)
lo, hi = np.full(len(e), 1e-3), np.full(len(e), 4.)
for _ in range(40):
    m = (lo + hi) / 2; fz = bsc(e.S.values, e.strike.values, T, m, r) - e.mid.values; hi = np.where(fz > 0, m, hi); lo = np.where(fz > 0, lo, m)
e['iv'] = (lo + hi) / 2; e['delta'] = P.bsp(e.S.values, e.strike.values, T, e.iv.values, r)[1] + 1
e = e[(e.iv > .05) & (e.iv < 3.9)]
pk = e.loc[(e.delta - .20).abs().groupby(e.date).idxmin()].set_index('date')
print(f"  Fridays with a 5-9 day IBIT call: {len(pk)} ({pk.index[0].date()}..{pk.index[-1].date()}); median delta {pk.delta.median():.2f}, "
      f"strike/spot {(pk.strike / pk.S).median():.3f}, credit {(pk.bid / pk.S).median() * 1e4:.0f} bp, IV {pk.iv.median():.0%}")
sess = ix[ix <= cl.index[-1]]
CC = {}
for k in SLV:
    pos = B['pos ' + k]; book = pd.Series(0., ix); rows = []
    for d0, x in pk.iterrows():
        if d0 not in ix or pos.get(d0, 0) <= 0: continue
        span = ix[(ix > d0) & (ix <= x.expiration)]
        flat = span[(pos.reindex(span) <= 0).to_numpy()]
        if len(flat):
            d1 = flat[0]; qq_ = q.loc[(d1, x.expiration, x.strike)].ask if (d1, x.expiration, x.strike) in q.index else np.nan
            if not qq_ > 0:
                st = cl.asof(d1); qq_ = max(st - x.strike, 0) + .5 * x.bid      # no quote: intrinsic plus half the credit
            how = 'bought back'
        else:
            d1 = span[-1] if len(span) else d0; qq_ = max(cl.asof(x.expiration) - x.strike, 0); how = 'expired'
        ret = (x.bid - qq_) / x.S; book[d1] += pos[d0] * ret
        rows.append((d0, d1, how, ret, cl.asof(x.expiration) / x.S - 1, pos[d0]))
    CC[k] = (book, pd.DataFrame(rows, columns=['d0', 'd1', 'how', 'ret', 'und', 'pos']))
    R = CC[k][1]
    print(f"  {k}: {len(R)} calls written, {(R.how == 'bought back').sum()} bought back early; per call median {R.ret.median() * 1e4:+.0f} bp, "
          f"hit {(R.ret > 0).mean():.0%}, worst {R.ret.min() * 1e4:+.0f} bp, sum {R.ret.sum() * 100:+.1f}%")
R = CC['btc sleeve'][1]; R['mo'] = R.d0.dt.to_period('M')
mo = (1 + cl.pct_change()).groupby(cl.index.to_period('M')).prod() - 1
tab = R.groupby('mo').agg(cc=('ret', 'sum'), n=('ret', 'size')); tab['ibit'] = mo.reindex(tab.index)
print("  per month (btc sleeve leg weeks): month IBIT return | covered-call P&L per $1 | calls")
for p_, x in tab.iterrows(): print(f"    {p_} IBIT {x.ibit * 100:+6.1f}% | calls {x.cc * 100:+5.2f}% | n {int(x.n)}")
ral = tab.ibit > .10
print(f"  rally months (IBIT > +10%): n {int(ral.sum())}, call P&L sum {tab.cc[ral].sum() * 100:+.1f}% | other months: n {int((~ral).sum())}, "
      f"sum {tab.cc[~ral].sum() * 100:+.1f}%")
O, A = O0.copy(), A0.copy()
for k in SLV: O[k] = B[k] - B['pos ' + k] * bill + CC[k][0]
Ov, Av = O.to_numpy(), A.to_numpy(); setG(G0)
print("\n== 47 BTC sleeve legs plus the IBIT covered call")
for k in SLV: row(f"  leg alone: {k} (base)", O0[k]); row(f"  leg alone: {k} + covered call", O[k])
row("  main weights, legs + covered call", pd.Series(ev(w0), ix))
w, nt = fitw([w0]); row("  refit mix, legs + covered call" + nt, pd.Series(ev(w), ix))
print("    overlays: " + ", ".join(f"{k} {v:.0%}" for k, v in zip(O.columns, w) if v > .005))
O, A = O0.copy(), A0.copy(); Ov, Av = O.to_numpy(), A.to_numpy()

# ---------------------------------------------------------------- 49
print("\n=== 49: hour-of-day execution of BTC sleeve entries and exits ===")
for k in ('btc sleeve',):
    pos = B['pos ' + k]; dp = pos.diff()
    ent = ix[(dp > 1e-9).to_numpy()]; ext = ix[(dp < -1e-9).to_numpy()]
    prev = pd.Series(ix[:-1], ix[1:])
    anchor = lambda t: prev.get(t, t - pd.Timedelta(days=1)).normalize() + pd.Timedelta(days=1)   # UTC close of the prior session date
    rows = []
    for kind, S_, sgn in (('entry', ent, 1), ('exit', ext, -1)):
        for t in S_:
            a = anchor(t) if kind == 'entry' else anchor(t)              # exits: position dropped from session t, i.e. sold at the same anchor
            if a not in hop.index: continue
            p0 = hop[a]
            for o in range(-23, 24):
                pt = hop.get(a + pd.Timedelta(hours=o), np.nan)
                rows.append((kind, t, o, sgn * np.log(p0 / pt), abs(dp[t])))
    X = pd.DataFrame(rows, columns=['kind', 't', 'o', 'sv', 'sz']).dropna()
    X['IS'] = X.t < '2024-01-01'
    for kind in ('entry', 'exit'):
        Y = X[X.kind == kind]; g = Y.groupby(['IS', 'o']).sv.agg(['median', 'mean', 'count', lambda s: (s > 0).mean()])
        g.columns = ['med', 'mean', 'n', 'hit']
        isg = g.loc[True]; best = int(isg['med'].idxmax())
        print(f"  {kind}s: n IS {int(isg.n.iloc[0])}, OOS {int(g.loc[False].n.iloc[0])} (offsets in hours from the modeled UTC-close fill)")
        for o in sorted({best, -9, -3, 14, 15, 20}):
            a_, b_ = g.loc[(True, o)], g.loc[(False, o)]
            print(f"    offset {o:+3d}h{' (best IS)' if o == best else '          '} IS med {a_['med'] * 1e4:+6.1f} bp mean {a_['mean'] * 1e4:+6.1f} hit {a_['hit']:.0%} | "
                  f"OOS med {b_['med'] * 1e4:+6.1f} mean {b_['mean'] * 1e4:+6.1f} hit {b_['hit']:.0%}")
        oos_best = int(g.loc[False]['med'].idxmax())
        print(f"    (OOS best offset would be {oos_best:+d}h: OOS med {g.loc[(False, oos_best)]['med'] * 1e4:+.1f} bp; IS med there "
              f"{g.loc[(True, oos_best)]['med'] * 1e4:+.1f} bp)")
        sz = Y[Y.o == best]; yrs = (ix[-1] - ix[0]).days / 365.25
        print(f"    best-IS offset, size-weighted saving per year on the leg: IS {(sz.sv * sz.sz)[sz.IS].sum() / 3.83 * 1e4:+.0f} bp, "
              f"OOS {(sz.sv * sz.sz)[~sz.IS].sum() / 2.98 * 1e4:+.0f} bp")

# ---------------------------------------------------------------- 50
print("\n=== 50: miner basket (MARA, RIOT, CLSK) 5-day return minus BTC's ===")
mn = pd.concat([P.px(t) for t in ('MARA', 'RIOT', 'CLSK')], axis=1).reindex(ix)
m5 = (mn / mn.shift(5) - 1).mean(axis=1)
uc = pd.Series([(pd.Timestamp(t) + pd.Timedelta(hours=16)).tz_localize('America/New_York').tz_convert('UTC').tz_localize(None) for t in ix], ix)
bu = pd.Series(hop.reindex(uc.values).values, ix)                                 # BTC at the US close
b5 = bu / bu.shift(5) - 1; sp = m5 - b5
yb = bu.shift(-5) / bu - 1
ok = sp.notna() & yb.notna(); lo, hi = sp[ok & IS].quantile([1 / 3, 2 / 3])
t50 = pd.Series(np.where(sp <= lo, 1, np.where(sp <= hi, 2, 3)), ix).where(sp.notna())
print(f"  spread available {sp.first_valid_index().date()}..; IS tercile cut-offs {lo * 100:+.1f}% / {hi * 100:+.1f}% (T1 = miners lag BTC)")
z = pd.DataFrame({'t': t50, 'y': yb}).dropna()
for nm, m in (('IS', z.index < '2024'), ('OOS', z.index >= '2024')):
    print(f"    BTC next 5 sessions {nm:3s} " + " | ".join(f"T{int(k)} n {len(g):4d} med {g.y.median() * 1e4:6.1f} p10 {g.y.quantile(.1) * 1e4:7.1f} "
                                                      f"hit {(g.y > 0).mean():.0%}" for k, g in z[m].groupby('t')))
tix = pv(t50.dropna()).replace(0, np.nan)
sleeve_by("miner spread tercile (T1 = miners lag BTC)", tix)
isr = pd.DataFrame({'t': tix[IS], 'r': per1()[IS]}).dropna().groupby('t').r.agg(lambda r: r.mean() / r.std())
worst = int(isr.idxmin()); print(f"  worst IS tercile for the sleeve: T{worst} (IS daily Sharpe {isr.round(3).to_dict()})")
btcgate(f"50 sleeve off in miner tercile T{worst} (picked in IS)", 1 - pv((t50 == worst).astype(float)))

# ---------------------------------------------------------------- 52
print("\n=== 52: BTC on US CPI days ===")
ev_ = pd.read_parquet('engine/.cache/econ/us_events_2020_2026.parquet'); ev_ = ev_[ev_.type == 'CPI']
cd = pd.DatetimeIndex(sorted(pd.to_datetime(ev_.date).dt.normalize().unique()))
dv = pd.read_parquet(sorted(_g.glob('engine/.cache/deribit/dvol_btc_1d_*.parquet'))[-1]).c; dv.index = pd.to_datetime(dv.index).rename(None)
imp = dv.shift(1) / np.sqrt(365) / 100                                             # implied 1-day move from the prior day's DVOL close
real = np.log(btc / btc.shift(1)).abs()
ratio = (real / imp).dropna()
isc = ratio.index.isin(cd)
print(f"  CPI days with DVOL: {int(isc.sum())} ({ratio.index[isc][0].date()}..)")
for d0 in ratio.index[isc]:
    print(f"    {d0.date()} implied {imp[d0] * 100:4.1f}% realized {real[d0] * 100:4.1f}% ratio {ratio[d0]:.2f}")
for nm, m in (('IS 2021-23', ratio.index < '2024'), ('OOS 2024+', ratio.index >= '2024')):
    a, b = ratio[m & isc], ratio[m & ~isc]
    print(f"  {nm}: CPI n {len(a)} median ratio {a.median():.2f}, share > 1 {(a > 1).mean():.0%} | other days n {len(b)} median {b.median():.2f}, "
          f"share > 1 {(b > 1).mean():.0%}")
cs = pd.Series(ix.isin(cd).astype(float), ix)
sleeve_by("CPI session (1) vs other (0)", cs.where(SP > 0))
r1 = per1()
for nm, m in (('IS', IS), ('OOS', ~IS)):
    x = r1[m & (cs > 0)].dropna()
    print(f"    sleeve on CPI sessions {nm}: n {len(x)}, sum {x.sum() * 100:+.1f}%, worst {x.min() * 100:+.1f}%, best {x.max() * 100:+.1f}%")
btcgate("52 sleeve paused on CPI sessions", 1 - cs)
