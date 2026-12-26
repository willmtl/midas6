"""Ideas100c (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: lead rechecks on the rerun live stack + crypto ideas 20, 17, 40.
Harness bh.py (main weights w0 with the rerun live stack = baseline).
  recheck 47  IBIT 0.20-delta ~7 DTE covered call on the BTC sleeve legs (ideas100b n46_52_crypto.py)
  recheck egg CALM 12% while BLS egg price (FRED APU0000708111) 3m change > +20%, dated month-end + 45 days (ideas100/mix_new.py)
  20  0.20-delta 14-DTE (10-18) IBIT covered call on the BTC capitulation sleeve; kill if the calls give up more in the
      leg's top-10 IBIT weeks than they collect in total
  17  call delta by prior-day Deribit DVOL: 0.10 below 45, 0.20 for 45-60, 0.30 above 60 (vs fixed 0.20)
  40  where a BTC leg's slice goes on its idle days: stack (main), T-bills, GLD, spot BTC (+ weekly IBIT call when listed)
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100c/n_crypto.py"""
exec(open('engine/experiments/ideas100c/bh.py').read())
r_ = lambda t: P.px(t).pct_change().reindex(ix).fillna(0)
BL = [k for k in ('btc sleeve gated', 'btc sleeve', 'btc capitulation')]
print("BTC legs main weights: " + ", ".join(f"{k} {w0[list(O0.columns).index(k)]:.0%}" for k in BL))
base_rows()

# ---------------------------------------------------------------- recheck 47
print("\n=== recheck: IBIT 0.20-delta weekly covered call on the BTC sleeve legs ===")
CC = {k: ccbook(B['pos ' + k]) for k in SLV}
for k in SLV: ccsum(k, CC[k][1])
ext("47 covered call on sleeve legs", {}, [], Omod={k: O0[k] + CC[k][0] for k in SLV})

# ---------------------------------------------------------------- recheck CALM
print("\n=== recheck: Cal-Maine 12% while egg price 3m change > +20% ===")
def mon(s):
    s = s.copy(); s.index = s.index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=45); return s
ga = pv(mon(P.fred('APU0000708111').pct_change(3) > .2))
print(f"  CALM active {ga[ix >= '2020-04'].mean():.0%} of days ({ga[IS].mean():.0%} IS, {ga[~IS].mean():.0%} OOS)")
cal = (r_('CALM') - bill) * ga
for wx in (.12, .06):
    ext(f"CALM {wx:.0%} eggs", {'calm eggs': (cal, ga)}, [wx], refit=wx == .12)

# ---------------------------------------------------------------- 20
print("\n=== 20: 0.20-delta 14-DTE IBIT covered call on the BTC capitulation sleeve ===")
pc = B['pos btc capitulation']
print(f"  capitulation leg held {(pc > 0).sum()} sessions ({(pc[ix >= '2024-11'] > 0).sum()} since IBIT options 2024-11)")
for nm, dd in (('14 DTE', (10, 18, 14)), ('7 DTE', (5, 9, 7))):
    bk, R = ccbook(pc, dte=dd)
    if not len(R):
        print(f"  {nm}: no calls (leg never held on a Friday with IBIT options)"); continue
    ccsum(nm, R)
    wk = R.sort_values('und', ascending=False).head(10)
    print(f"    top-10 underlying weeks: call P&L {wk.ret.sum() * 100:+.2f}% vs all calls collected {R.ret.sum() * 100:+.2f}% "
          f"-> {'KILL' if -wk.ret.sum() > R.ret.sum() else 'kill test passed'}")
    ext(f"20 capitulation call {nm}", {}, [], Omod={'btc capitulation': O0['btc capitulation'] + bk}, refit=False)

# ---------------------------------------------------------------- 17
print("\n=== 17: covered-call delta by DVOL (0.10 < 45, 0.20 45-60, 0.30 > 60) ===")
dv = pd.read_parquet(sorted(_g.glob('engine/.cache/deribit/dvol_btc_1d_*.parquet'))[-1]).c; dv.index = pd.to_datetime(dv.index).rename(None)
dvp = dv.shift(1)
dfun = lambda d: (lambda v: .20 if not v == v else (.10 if v < 45 else (.20 if v <= 60 else .30)))(dvp.asof(d))
fr = ICALLS.date.drop_duplicates(); bands = pd.Series([dfun(d) for d in fr]).value_counts().sort_index()
print("  Fridays by target delta: " + ", ".join(f"{k:.2f}: {v}" for k, v in bands.items()))
CD = {k: ccbook(B['pos ' + k], delta=dfun) for k in SLV}
for k in SLV: ccsum(k + ' DVOL delta', CD[k][1])
e17, _ = ext("17 DVOL-delta covered call", {}, [], Omod={k: O0[k] + CD[k][0] for k in SLV}, refit=False)
O, A = O0.copy(), A0.copy(); O.update({});
for k in SLV: O[k] = O0[k] + CC[k][0]
Ov, Av = O.to_numpy(), A.to_numpy(); e47 = pd.Series(ev(w0), ix); O, A = O0.copy(), A0.copy(); Ov, Av = O.to_numpy(), A.to_numpy()
judge('fixed 0.20 covered call', e17, e47)
for lo_ in (.15,):                                                    # one gentler alternative: 0.15 / 0.20 / 0.25
    df2 = lambda d: (lambda v: .20 if not v == v else (.15 if v < 45 else (.20 if v <= 60 else .25)))(dvp.asof(d))
    C2 = {k: ccbook(B['pos ' + k], delta=df2) for k in SLV}
    e2, _ = ext("17b DVOL-delta 0.15/0.20/0.25", {}, [], Omod={k: O0[k] + C2[k][0] for k in SLV}, refit=False)
    judge('fixed 0.20 covered call', e2, e47)

# ---------------------------------------------------------------- 40
print("\n=== 40: where a BTC leg's slice goes on its idle days ===")
print("  Main strategy today: a leg's idle slice is held by the stack. Alternatives replace the stack on that slice only")
print("  (O[leg] += (1 - pos) x (alt - stack), both excess over bills), so total use is unchanged (no margin).")
gld, btr = r_('GLD') - bill, f(btc).pct_change().fillna(0) - bill
print("  idle share of each leg (sessions 2020-04+): " + ", ".join(f"{k} {(B['pos ' + k][ix >= '2020-04'] <= 0).mean():.0%}" for k in BL))
idle = {k: 1 - B['pos ' + k].clip(0, 1) for k in BL}
ccI = {k: ccbook(idle[k])[0] for k in BL}
for nm, alt in (('T-bills', 0 * bill), ('GLD', gld), ('spot BTC + weekly IBIT call', 'cc')):
    Om = {k: O0[k] + idle[k] * ((btr + ccI[k] if isinstance(alt, str) else alt) - G0) for k in BL}
    ext(f"40 idle BTC slice -> {nm}", {}, [], Omod=Om, refit=nm == 'GLD')
