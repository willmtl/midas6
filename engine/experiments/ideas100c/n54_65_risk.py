"""Ideas 54-56, 59-65 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: risk rules on the main strategy (rerun main, main
weights, no leverage; bh.py harness and the n41_52_alloc.py helpers: scaled() / run() / dd_eps(); any cut goes to the stack
unless a row says otherwise; 10 bp per unit change of a scale, 30 bp on the BTC legs).
  54 semis (SIC 3674) <= 35% of overlay capital: semis slices of the shares leg (w/20 per open trade) and of the buyback leg (w/n per
     name) are cut pro rata (same-day composition; the trades are known at the open).
  55 QQQ beta budget: sum of w_k x beta_k (60-day beta of each overlay column's own stream, prior day) + stack share x stack beta
     <= 1.0; overlays trimmed, never the stack.
  56 staggered re-entry after the VIX/VIX3M > 1.05 gate: overlays back a third a week (0.5 -> 0.67 -> 0.83 -> 1 every 5 sessions).
  59 GLD 10% of equity taken from the overlays (pro rata), with a control: the same overlay cut with no GLD (to the stack).
  60 BTC sleeve stop: a BTC sleeve episode (gated or ungated) down 15% from entry -> out until the next fresh entry.
  61 buyback: max 2 entries per name per calendar month (later entries skipped, slice to the stack); kill line: the 12% name cap.
  62 Kritzman-Li turbulence (9 sector SPDRs + TLT + GLD, 252-day Mahalanobis, prior day > trailing 252-day 90th percentile)
     -> overlays x0.5; alone and on top of the VIX/VIX3M gate.
  63 buyback day trade -3% intraday stop (buyback_authsize_intraday_rows.csv 'stop 3%' vs '09:30-15:55').
  64 DVOL 5-day change > +20% (prior day) -> BTC legs x0.5.
  65 Cboe VX front / second month settle: VX1 > VX2 (prior day) -> overlays x0.5; vs and with VIX/VIX3M > 1.05.
(66 BTC legs <= 40% is in n41_52_alloc.py.)"""
import glob
src = open('engine/experiments/ideas100c/n41_52_alloc.py').read()
exec(src[:src.index("# ---------------------------------------------------------------- 41")])
ACT = [k for k in COLS if W[k] > .005]
gv = pd.Series(np.where(VG, .5, 1.), ix)
E41 = run("41 VIX/VIX3M gate (lead, reference)", {k: gv for k in ACT})
wsh, wbb = W['shares'], W['buyback']
BX = sum(A0[k] * W[k] for k in BL)

# ---------------------------------------------------------------- buyback per name (as combo_longonly3.py)
from engine import data
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc']).reset_index(drop=True)
spy = data.bars('SPY'); spy.index = pd.to_datetime(spy.index).normalize()
E['td'] = ix[np.minimum(ix.searchsorted(E.filed) + 1, len(ix) - 1)]
E = E[E.filed >= ix[0] - pd.Timedelta(days=5)].reset_index(drop=True)
E['raw'] = E.oc + (spy.close / spy.open - 1).reindex(E.td).values
E['x'] = E.raw - .001 - bill.reindex(E.td).values                   # per-name excess over bills
nb = E.groupby('td').size().reindex(ix).fillna(0)
chk = (E.groupby('td').x.mean().reindex(ix).fillna(0) - O0['buyback']).abs()
print(f"\nbuyback rebuild vs harness stream: max abs diff {chk.max():.2e} on {int((chk > 1e-6).sum())} days, corr "
      f"{np.corrcoef(E.groupby('td').x.mean().reindex(ix).fillna(0), O0['buyback'])[0, 1]:.3f}; days with trades: rebuild {int((nb > 0).sum())}, harness {int((A0['buyback'] > 0).sum())}")
_c = pd.DataFrame({'re': E.groupby('td').x.mean().reindex(ix).fillna(0), 'h': O0['buyback'], 'n': nb}); print(_c[(_c.re - _c.h).abs() > 1e-3].head(8))


def bbmod(m, lbl=None):
    """m: per-row multiplier of E (0 = skipped). Returns (O, A) of the buyback column."""
    d = E.assign(m=m).groupby('td')
    o = O0['buyback'] + (d.apply(lambda g: ((g.m - 1) * g.x).sum() / len(g))).reindex(ix).fillna(0)
    a = A0['buyback'] * d.m.mean().reindex(ix).fillna(1.)
    return o, a


# ---------------------------------------------------------------- 54
print("\n=== 54: semis <= 35% of overlay capital ===")
cik = json.load(open('engine/.cache/backend/bb/sec_ticker_cik.json')); sic = json.load(open('engine/.cache/backend/bb/sic.json'))
hv = json.load(open('engine/.cache/hivol_ref_sic.json'))
def is_semi(t):
    c = cik.get(t) or cik.get(str(t).replace('.', '-'))
    s = sic.get(str(int(c))) if c else None
    if s is not None: return str(s) == '3674'
    return hv.get(t, '') == 'SEMICONDUCTORS & RELATED DEVICES'
kk = capped(20); TK = TT[kk].reset_index(drop=True); MK = M[kk]; OPK = (MK != 0)
sem_t = TK.t.map(is_semi).fillna(False).to_numpy(bool)
E['semi'] = E.ticker.map(is_semi).fillna(False)
print(f"  semis: {sem_t.sum()} of {len(TK)} shares-leg trades, {int(E.semi.sum())} of {len(E)} buyback trades; tickers "
      + ", ".join(sorted(set(TK.t[sem_t]) | set(E.ticker[E.semi])))[:400])
o_ch = pd.Series(MK.sum(0), ix) * .5 - pd.Series(OPK.sum(0), ix) / 20 * bill
print(f"  shares rebuild vs harness stream: max abs diff {(o_ch - O0['shares']).abs().max():.2e}")
sh_sem = pd.Series(OPK[sem_t].sum(0), ix) / 20 * wsh
bb_sem = (E[E.semi].groupby('td').size() / E.groupby('td').size()).reindex(ix).fillna(0) * wbb * (A0['buyback'] > 0)
sem = sh_sem + bb_sem
s54 = (np.minimum(1, .35 / .65 * (USE0 - sem).clip(lower=0) / sem.where(sem > 0))).fillna(1.)
print(f"  semis share of overlay capital: median {(sem / USE0.where(USE0 > 0)).median():.0%} on days with any, "
      f"> 35% on {(s54 < 1).sum()} days ({(s54[~IS] < 1).sum()} OOS); median cut on those {1 - s54[s54 < 1].median():.0%}")
mult = np.ones(MK.shape); mult[sem_t] = s54.to_numpy()[None, :]
o54 = pd.Series((MK * mult).sum(0), ix) * .5 - pd.Series((OPK * mult).sum(0), ix) / 20 * bill
a54 = pd.Series((OPK * mult).sum(0), ix) / 20
ob, ab = bbmod(np.where(E.semi, s54.reindex(E.td).values, 1.))
e54 = run("54 semis cap 35%", Om2={'shares': o54, 'buyback': ob}, Am2={'shares': a54, 'buyback': ab})

# ---------------------------------------------------------------- 55
print("\n=== 55: QQQ beta budget <= 1.0 (overlays trimmed) ===")
bt = lambda s: (s.rolling(60).cov(qq) / qq.rolling(60).var()).shift(1)
bG = bt(Gv if isinstance(Gv, pd.Series) else pd.Series(Gv, ix)).fillna(1.)
bO = sum(W[k] * bt(O0[k]).fillna(0) for k in ACT)
U1 = USE0.shift(1).fillna(0)
tot = bO + (1 - U1).clip(0, 1) * bG
den = (bO - U1 * bG)
g55 = pd.Series(np.where((tot > 1) & (den > 0), ((1 - bG) / den.where(den > 0)).clip(0, 1), 1.), ix).fillna(1.)
print(f"  total beta (prior day): median {tot.median():.2f}, p90 {tot.quantile(.9):.2f}, max {tot.max():.2f}; > 1 on {(tot > 1).sum()} days "
      f"({(tot[~IS] > 1).sum()} OOS); stack beta median {bG.median():.2f}, overlays' beta median {bO.median():.2f}")
e55 = run("55 beta budget 1.0", {k: g55 for k in ACT})

# ---------------------------------------------------------------- 56
print("\n=== 56: staggered re-entry after the VIX/VIX3M gate ===")
g56 = gv.to_numpy().copy(); since = 999
for i in range(len(ix)):
    if VG.iloc[i]: since = 0; g56[i] = .5
    else:
        since += 1; g56[i] = min(1., .5 + .5 / 3 * ((since - 1) // 5 + 1))   # off-days 1-5: 0.67, 6-10: 0.83, then 1
g56 = pd.Series(g56, ix)
print(f"  days below 1: gate {(gv < 1).sum()}, staggered {(g56 < 1).sum()}")
e56 = run("56 gate + staggered re-entry", {k: g56 for k in ACT})
judge('41 gate', e56, E41)

# ---------------------------------------------------------------- 59
print("\n=== 59: GLD 10% from the overlays ===")
g59 = (1 - .10 / USE0.where(USE0 > 0)).clip(0, 1).fillna(1.)
cut = USE0 * (1 - g59)
print(f"  overlay capital actually freed: median {cut.median():.1%} (can be < 10% when the overlays use < 10%)")
e59 = run("59 GLD 10% from overlays", {k: g59 for k in ACT}, {'gld59': (cut * gld, cut)}, [1.])
c59 = run("59 CONTROL same overlay cut, no GLD", {k: g59 for k in ACT})
judge('59 control', e59, c59)
e59b = run("59b GLD 10% from the stack (reference)", None, {'gld59': (.10 * gld, pd.Series(.10, ix))}, [1.])

# ---------------------------------------------------------------- 60
print("\n=== 60: BTC sleeve -15% stop until the next fresh entry ===")
GM60 = {}
for k in ('btc sleeve gated', 'btc sleeve'):
    p = B['pos ' + k] > 0; r = B[k] / B['pos ' + k].where(B['pos ' + k] > 0)  # per $1 of position
    g = np.ones(len(ix)); cum = 0.; out = False; nst = 0; saved = []
    for i in range(len(ix)):
        if p.iloc[i] and (i == 0 or not p.iloc[i - 1]): cum = 0.; out = False
        if out: g[i] = 0.; saved[-1] += float(np.nan_to_num(r.iloc[i])) if p.iloc[i] else 0.
        if p.iloc[i]:
            cum = (1 + cum) * (1 + float(np.nan_to_num(r.iloc[i]))) - 1
            if not out and cum <= -.15: out = True; nst += 1; saved.append(0.)
    GM60[k] = pd.Series(g, ix)
    epi = (p & ~p.shift(1, fill_value=False)).cumsum()[p]; rr = np.log1p(r[p].fillna(0)).groupby(epi)
    wst = (np.exp(rr.cumsum()) - 1).groupby(epi).min()
    print(f"  {k}: {int(epi.max())} episodes; worst in-episode drawdown from entry per episode: median {wst.median():+.0%}, min {wst.min():+.0%}")
    print(f"  {k}: {nst} stops; leg return after the stop, per stop (what the stop skipped): "
          + ", ".join(f"{s:+.0%}" for s in saved))
e60 = run("60 BTC sleeve stop -15%", GM60)

# ---------------------------------------------------------------- 61
print("\n=== 61: buyback max 2 entries per name per month ===")
E = E.sort_values(['td', 'ticker'], kind='stable')
rk = E.groupby([E.ticker, E.td.dt.to_period('M')]).cumcount()
E = E.sort_index(); rk = rk.sort_index()
m61 = (rk < 2).astype(float).to_numpy()
print(f"  entries per name per month: max {int(rk.max()) + 1}; names with 2+: {int((rk >= 1).sum())}")
print(f"  entries skipped: {int((m61 == 0).sum())} of {len(E)} ({int(((m61 == 0) & (E.td >= '2024')).sum())} OOS); "
      f"names: " + ", ".join(E.ticker[m61 == 0].value_counts().head(8).index))
print(f"  skipped trades' own excess return: sum {E.x[m61 == 0].sum():+.2%}, median {E.x[m61 == 0].median():+.2%}")
ob, ab = bbmod(m61)
e61 = run("61 max 2 per name per month", Om2={'buyback': ob}, Am2={'buyback': ab})
r1 = pd.Series(np.where(nb > 0, np.minimum(1, nb * .12 / wbb), 1), ix)
c61 = run("61 kill line: 12% name cap (n53 lead)", Om2={'buyback': O0['buyback'] * r1}, Am2={'buyback': A0['buyback'] * r1})
judge('12% cap', e61, c61)

# ---------------------------------------------------------------- 62
print("\n=== 62: Kritzman-Li turbulence gate ===")
TKS = ['XLB', 'XLE', 'XLF', 'XLI', 'XLK', 'XLP', 'XLU', 'XLV', 'XLY', 'TLT', 'GLD']
R = pd.DataFrame({t: P.px(t).pct_change() for t in TKS}); R.index = pd.to_datetime(R.index); R = R.dropna()
tu = pd.Series(np.nan, R.index); Rv = R.to_numpy()
for i in range(252, len(R)):
    w = Rv[i - 252:i]; mu = w.mean(0); C = np.cov(w.T); d = Rv[i] - mu
    tu.iloc[i] = float(d @ np.linalg.pinv(C) @ d)
thr = tu.rolling(252, min_periods=120).quantile(.9).shift(1)
TG = pv(tu > thr).astype(bool)
print(f"  turbulence above its 90th pct (prior day) on {TG.mean():.0%} of days; overlap with VIX/VIX3M gate {(TG & VG).sum()} of {VG.sum()} gate days")
g62 = pd.Series(np.where(TG, .5, 1.), ix)
e62 = run("62 turbulence gate alone", {k: g62 for k in ACT})
g62b = pd.Series(np.where(TG | VG, .5, 1.), ix)
e62b = run("62 turbulence OR VIX/VIX3M gate", {k: g62b for k in ACT})
judge('41 gate', e62b, E41)

# ---------------------------------------------------------------- 63
print("\n=== 63: buyback -3% intraday stop ===")
I = pd.read_csv('engine/reports/buyback_authsize_intraday_rows.csv', parse_dates=['filed'])
I = I.drop_duplicates(['t', 'filed']).set_index(['t', 'filed'])
key = list(zip(E.ticker, E.filed))
st = np.array([float(I['stop 3%'].get(k_, np.nan)) if k_ in I.index else np.nan for k_ in key])
fu = np.array([float(I['09:30-15:55'].get(k_, np.nan)) if k_ in I.index else np.nan for k_ in key])
hit = ~np.isnan(st) & (np.abs(st - fu) > 1e-9)
print(f"  buyback trades with intraday bars: {int((~np.isnan(st)).sum())} of {len(E)}; stopped {int(hit.sum())}; "
      f"stopped trades that closed green anyway {np.mean(fu[hit] > 0):.0%} (kill > 30%); stop minus hold: sum {np.nansum((st - fu)[hit]):+.2%}, "
      f"median {np.nanmedian((st - fu)[hit]):+.2%}")
E['x63'] = E.x + np.where(hit, st - fu, 0)
o63 = O0['buyback'] + E.assign(dx=E.x63 - E.x).groupby('td').apply(lambda g: g.dx.sum() / len(g)).reindex(ix).fillna(0)
e63 = run("63 buyback -3% stop", Om2={'buyback': o63})

# ---------------------------------------------------------------- 64
print("\n=== 64: DVOL jump -> BTC legs x0.5 ===")
dv = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob('engine/.cache/deribit/dvol_btc_1d_*.parquet'))])
if 'c' not in dv.columns: print(dv.head())
if not isinstance(dv.index, pd.DatetimeIndex):
    tc = [c for c in dv.columns if 't' in c.lower() or 'date' in c.lower()][0]; dv.index = pd.to_datetime(dv[tc], unit='ms' if dv[tc].dtype.kind in 'iu' else None)
dv.index = pd.to_datetime(dv.index).tz_localize(None).normalize(); dv = dv[~dv.index.duplicated(keep='last')].sort_index()
jm = dv.c / dv.c.shift(5) - 1
DG = pv(jm > .2).astype(bool) & (pd.Series(ix, ix) >= dv.index[0])
print(f"  DVOL from {dv.index[0]:%Y-%m-%d}; jump > 20% in 5 days on {int(DG.sum())} days, {int((DG & ~DG.shift(1, fill_value=False)).sum())} episodes "
      f"(BTC legs on during them: {int((DG & (BX > 0)).sum())} days)")
g64 = pd.Series(np.where(DG, .5, 1.), ix)
e64 = run("64 DVOL jump gate", {k: g64 for k in BL})

# ---------------------------------------------------------------- 65
print("\n=== 65: VX1 > VX2 (Cboe settlements) ===")
rows = []
for p in sorted(glob.glob('engine/.cache/cboe_vx/VX_*.csv')):
    x = pd.read_csv(p); x['exp'] = pd.Timestamp(p[-14:-4]); rows.append(x[['Trade Date', 'Settle', 'exp']])
V_ = pd.concat(rows, ignore_index=True); V_['d'] = pd.to_datetime(V_['Trade Date']); V_ = V_[(V_.Settle > 0) & (V_.d < V_.exp)]
V_ = V_.sort_values(['d', 'exp']); g_ = V_.groupby('d')
vx1, vx2 = g_.Settle.nth(0), g_.Settle.nth(1)
vx1 = pd.Series(vx1.values, V_.loc[vx1.index, 'd'].values) if not isinstance(vx1.index, pd.DatetimeIndex) else vx1
vx2 = pd.Series(vx2.values, V_.loc[vx2.index, 'd'].values) if not isinstance(vx2.index, pd.DatetimeIndex) else vx2
sp = (vx1 / vx2).dropna()
XG = pv(sp > 1).astype(bool)
print(f"  VX1/VX2 days {len(sp)} from {sp.index.min():%Y-%m-%d}; backwardation (prior day) on {XG.mean():.1%} of days, "
      f"{int((XG & ~XG.shift(1, fill_value=False)).sum())} episodes; overlap with VIX/VIX3M gate {(XG & VG).sum()} of {VG.sum()}; "
      f"first day of each VIX gate episode already flagged by VX a day or more before: "
      f"{sum(bool(XG.iloc[max(0, i - 3):i + 1].any()) for i in np.flatnonzero(VG & ~VG.shift(1, fill_value=False)))} of {int((VG & ~VG.shift(1, fill_value=False)).sum())}")
g65 = pd.Series(np.where(XG, .5, 1.), ix)
e65 = run("65 VX backwardation gate alone", {k: g65 for k in ACT})
judge('41 gate', e65, E41)
g65b = pd.Series(np.where(XG | VG, .5, 1.), ix)
e65b = run("65 VX backwardation OR VIX/VIX3M gate", {k: g65b for k in ACT})
judge('41 gate', e65b, E41)
