"""Margin-only leads, part 3: SMH 0.20-delta weekly cash-secured put, only while SMH > its 200-day average (idea 6).
Can it add CAGR and Sharpe to the main strategy with gross <= 100% (the put fully cash-secured: strike x 100 of collateral
counts as capital)? Funding sources, size sweep, headroom cap, gate tightening, a put credit spread (same short put,
long 0.05 / 0.10 delta wing; capital = width) sized per $ of width and at matched delta, robustness, margin reference.

Cycles: the last session of each week (Friday, Thursday before a holiday), 15:50 NBBO (chain_1550, data.chain_day),
the expiration 5-9 days out nearest 7; put whose Black-Scholes |delta| (IV from mid, spot from put-call parity at 15:50)
is nearest 0.20. Fill = bid + 25% of the spread (bid and mid as checks); a wing is bought at ask - 25% of the spread.
Daily mark to market at the closing NBBO mid (chain_eod), settled at intrinsic on the unadjusted close of the last session
<= expiration; cycles spanning a split dropped. Gate known at entry (SMH adjusted close the session before vs its 200-day
average). Return per $1 of collateral (strike) is the excess over bills (the collateral sits in bills); commission
$0.65 per contract per leg. Harness: margin_leads_h.py. Run in Docker:
deck-stack exec backend -- timeout 1500 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100c/margin_leads_smh.py"""
exec(open('engine/experiments/ideas100c/margin_leads_h.py').read())
import glob as _glob, os as _os


def _N(x):
    """standard normal cdf (Abramowitz-Stegun 7.1.26, |error| < 1.5e-7), vectorized (no scipy in the backend)"""
    x = np.asarray(x, float); z = np.abs(x) / np.sqrt(2); t = 1 / (1 + .3275911 * z)
    erf = 1 - t * (.254829592 + t * (-.284496736 + t * (1.421413741 + t * (-1.453152027 + t * 1.061405429)))) * np.exp(-z * z)
    return .5 * (1 + np.sign(x) * erf)


from engine import data as _data
basehdr()

D_ = 'engine/.cache/chain_1550/SMH/days'
b_ = _data.bars('SMH', '2019-01-01', '2026-12-24')
CLS, ADJ = b_['close'].astype(float), b_['adj_close'].astype(float)
bi = pd.to_datetime(b_.index).normalize(); CLS.index = ADJ.index = bi
SPL = (CLS / ADJ)                                                     # jumps by the split factor on a split
sma200 = ADJ.rolling(200).mean(); rv20 = ADJ.pct_change().rolling(20).std() * 252 ** .5
eod = pd.concat([pd.read_parquet(p) for p in sorted(_glob.glob('engine/.cache/chain_eod/SMH/20*.parquet'))], ignore_index=True)
eod = eod[eod.right == 'P'].astype({'date': 'datetime64[ns]', 'expiration': 'datetime64[ns]', 'strike': float, 'bid': float, 'ask': float})
eod = eod[(eod.bid >= 0) & (eod.ask > 0) & (eod.ask >= eod.bid)].drop_duplicates(['date', 'expiration', 'strike'], keep='last')
eod['mid'] = (eod.bid + eod.ask) / 2
EM = eod.set_index(['expiration', 'strike', 'date'])['mid'].sort_index()


def pdelta(s, k, t, mid):
    """Black-Scholes put delta (r = 0) at the IV pricing mid (bisection, vectorized); also returns the IV"""
    lo, hi = np.full(len(k), 1e-3), np.full(len(k), 5.0); sq = np.sqrt(t)
    for _ in range(60):
        v = (lo + hi) / 2; d1 = (np.log(s / k) + v * v * t / 2) / (v * sq); d2 = d1 - v * sq
        p = k * _N(-d2) - s * _N(-d1)
        hi = np.where(p > mid, v, hi); lo = np.where(p > mid, lo, v)
    v = (lo + hi) / 2; d1 = (np.log(s / k) + v * v * t / 2) / (v * sq)
    return _N(d1) - 1, v


wk = pd.Series(bi, bi); wk = wk.groupby(wk.dt.to_period('W-FRI')).max(); wk = wk[wk >= '2020-01-01']
FILLS = {'bid + 25%': .25, 'bid': 0., 'mid': .5}
CY = []; miss = dict(file=0, noexp=0, split=0)
for d in wk:
    fp = f"{D_}/{d:%Y%m%d}.parquet"
    if not _os.path.exists(fp):
        miss['file'] += 1; continue
    g = pd.read_parquet(fp)
    if g.empty:
        miss['file'] += 1; continue
    g = g.astype({'expiration': 'datetime64[ns]', 'strike': float, 'bid': float, 'ask': float})
    g['dte'] = (g.expiration - d).dt.days
    ex = g[g.dte.between(5, 9)]
    if ex.empty:
        miss['noexp'] += 1; continue
    e = ex.expiration.iloc[int(np.argmin((ex.dte - 7).abs().to_numpy()))]
    h = g[(g.expiration == e) & (g.bid > 0) & (g.ask >= g.bid)]
    c0 = CLS.get(d, np.nan)
    pc = h.pivot_table(index='strike', columns='right', values='bid', aggfunc='first')
    pa = h.pivot_table(index='strike', columns='right', values='ask', aggfunc='first')
    if 'C' in pc and 'P' in pc:
        par = ((pc.C + pa.C) / 2 - (pc.P + pa.P) / 2 + pc.index.to_series()).dropna()
        par = par.iloc[np.argsort(np.abs(par.index.to_numpy() - c0))[:3]] if len(par) else par
        s = float(par.median()) if len(par) else c0
    else:
        s = c0
    P = h[h.right == 'P'].copy()
    if len(P) < 4 or not np.isfinite(s):
        miss['noexp'] += 1; continue
    t = (int((e - d).days) + .25) / 365; P['mid'] = (P.bid + P.ask) / 2
    P['delta'], P['iv'] = pdelta(s, P.strike.to_numpy(), t, P.mid.to_numpy())
    P = P[P.mid > 0]
    if e > bi.max():                                                 # not expired by the end of the data
        miss['noexp'] += 1; continue
    sd = bi[bi <= e].max()
    if not (SPL[sd] / SPL[d] > .7 and SPL[sd] / SPL[d] < 1.4):
        miss['split'] += 1; continue
    path = bi[(bi > d) & (bi <= sd)]
    pick = lambda tg: P.iloc[int(np.argmin(np.abs(P.delta.to_numpy() + tg)))]
    sh_ = pick(.20); atm = pick(.50)
    def marks(K):
        try:
            m = EM.loc[(e, K)]
        except KeyError:
            m = pd.Series(dtype=float)
        v = m.reindex(path).ffill()
        v.iloc[-1] = max(K - CLS[sd], 0.)
        return v.bfill().fillna(max(K - CLS[sd], 0.)).to_numpy()   # a missing early mark: the next known one
    row = dict(d=d, e=e, sd=sd, s=s, path=path, K=sh_.strike, dl=sh_.delta, bid=sh_.bid, ask=sh_.ask, V=marks(sh_.strike),
               iv_atm=atm.iv, rv=rv20.get(bi[bi < d].max(), np.nan),
               up200=ADJ[bi[bi < d].max()] / sma200[bi[bi < d].max()], wings={})
    for wt in (.05, .10):
        w_ = P[P.strike < sh_.strike]
        if w_.empty: continue
        w = w_.iloc[int(np.argmin(np.abs(w_.delta.to_numpy() + wt)))]
        row['wings'][wt] = dict(K=w.strike, dl=w.delta, bid=w.bid, ask=w.ask, V=marks(w.strike))
    CY.append(row)
print(f"\nSMH weekly cycles: {len(CY)} built; skipped: no chain file {miss['file']}, no 5-9 day expiration {miss['noexp']}, "
      f"split inside {miss['split']}; weeks {len(wk)}")

IXP = pd.Index(ix)
ENT = pd.Series(range(len(CY)), [c['d'] for c in CY])


def stream(kind='csp', fill=.25, wing=.05, gate=None, matched=False):
    """r (excess per $1 of capital), a (capital share 0..: 1 = strike of collateral; matched: the spread count with the
    CSP's delta) on ix, plus per-cycle returns (on capital). gate(c) -> bool at entry."""
    pnl = np.zeros(len(ix)); act = np.zeros(len(ix)); cyc = []
    for c in CY:
        if gate is not None and not gate(c): continue
        com = .65 / 100
        if kind == 'csp':
            prem = c['bid'] + fill * (c['ask'] - c['bid']); V = c['V']; cap = c['K']; n = 1.; com_ = com
        else:
            if wing not in c['wings']: continue
            w = c['wings'][wing]; width = c['K'] - w['K']
            prem = (c['bid'] + fill * (c['ask'] - c['bid'])) - (w['ask'] - fill * (w['ask'] - w['bid']))
            V = c['V'] - w['V']; cap = width; com_ = 2 * com
            n = (abs(c['dl']) / max(abs(c['dl']) - abs(w['dl']), .02)) if matched else 1.
        prev = np.r_[prem, V[:-1]]; dp = (prev - V) / cap; dp[0] -= com_ / cap
        units = n * cap / c['K'] if matched else 1.
        pos = IXP.get_indexer(c['path'])
        ok = pos >= 0
        pnl[pos[ok]] += units * dp[ok]; act[pos[ok]] += units
        cyc.append(dict(d=c['d'], ret=float(dp.sum()), units=units))
    r = np.where(act > 0, pnl / np.maximum(act, 1e-12), 0.)
    return pd.Series(r, ix), pd.Series(act, ix), pd.DataFrame(cyc)


vgate = pd.Series(VG, ix)
GT = {'SMH > 200d (as found)': lambda c: c['up200'] > 1,
      'SMH > 200d and IV > RV20': lambda c: c['up200'] > 1 and c['iv_atm'] > c['rv'],
      'SMH > 5% above 200d': lambda c: c['up200'] > 1.05,
      'SMH > 200d and VIX calm': lambda c: c['up200'] > 1 and not bool(vgate.get(c['d'], False)),
      'every week (no gate)': None}


def cycstat(lbl, cy):
    if cy.empty:
        print(f"  {lbl}: no cycles"); return
    yy = cy.d.dt.year; is_ = yy <= 2023
    q = lambda z: f"n {len(z):3d} mean {z.mean():+.2%} med {z.median():+.2%} win {np.mean(z > 0):.0%} worst {z.min():+.1%} sum {z.sum():+.0%}"
    print(f"  {lbl:46s} | IS {q(cy.ret[is_])} | OOS {q(cy.ret[~is_])}")
    print(f"      by year (sum of cycle returns on capital, cycles): " + " ".join(f"{y} {cy.ret[yy == y].sum():+.0%} ({(yy == y).sum()})" for y in sorted(set(yy))))


print("\n--- per-cycle return on capital (cash-secured: per $ of strike; spread: per $ of width) ---")
for k, gt in GT.items():
    cycstat(f"put 0.20 delta, fill bid+25% [{k}]", stream('csp', .25, gate=gt)[2])
g0 = GT['SMH > 200d (as found)']
for fn, fv in FILLS.items():
    cycstat(f"put 0.20 delta, fill {fn} [SMH > 200d]", stream('csp', fv, gate=g0)[2])
for wing in (.05, .10):
    cycstat(f"put spread 0.20/{wing:.2f}, fill bid+25% [SMH > 200d]", stream('spread', .25, wing, g0)[2])
cy0 = stream('csp', .25, gate=g0)[2]
print(f"  short strike: |delta| median {np.median([abs(c['dl']) for c in CY]):.2f}, "
      f"cushion median {np.median([1 - c['K'] / c['s'] for c in CY]):.1%}; worst 5 cycles (as found): "
      + ", ".join(f"{r.d:%Y-%m-%d} {r.ret:+.1%}" for r in cy0.nsmallest(5, 'ret').itertuples()))

LEGS = {k: stream('csp', .25, gate=gt)[:2] for k, gt in GT.items()}
print("\n--- leg alone (per $1 of capital, excess over bills) ---")
for k, (r, a) in LEGS.items():
    legalone(f"put [{k}]", r, a.clip(upper=1))
SPR = {f"put spread 0.20/{w:.2f}{' matched delta' if m else ''}": stream('spread', .25, w, g0, m)[:2] for w in (.05, .10) for m in (False, True)}
for k, (r, a) in SPR.items():
    legalone(k, r, a.clip(upper=1))
    print(f"      capital per cash-secured put equivalent: mean {a[a > 0].mean():.2f}")

r0, a0 = LEGS['SMH > 200d (as found)']
cands = grid('SMH 0.20-delta put [SMH > 200d]', (r0, a0), 0.)
grid('SMH 0.20-delta put [SMH > 200d] on W0', (r0, a0), 0., funds=(('stack', True), ('idle', False), ('btc', False)), ctl=False, base='W0')
print("\n--- SMH put: fill sensitivity (stack capped / idle / overlays) ---")
for fn, fv in FILLS.items():
    if fv == .25: continue
    cands += grid(f"SMH 0.20-delta put [SMH > 200d] fill {fn}", stream('csp', fv, gate=g0)[:2], 0., funds=(('stack', True), ('idle', False), ('overlays', False)), ctl=False)
print("\n--- SMH put: gate tightening (stack capped / idle / BTC-funded / overlays-funded) ---")
for k in list(LEGS)[1:]:
    cands += grid(f"SMH 0.20-delta put [{k}]", LEGS[k], 0., funds=(('stack', True), ('idle', False), ('btc', False), ('overlays', False)), ctl=False)
print("\n--- SMH put credit spread instead (capital = width; matched delta = as many spreads as one cash-secured put's delta) ---")
for k, lg in SPR.items():
    cands += grid(k + ' [SMH > 200d]', lg, 0., sizes=(.15, .3, .5, .75, 1.) if 'matched' in k else SIZES,
                  funds=(('stack', True), ('idle', False), ('btc', False), ('overlays', False)), ctl=False)
cands += colfund('SMH 0.20-delta put [SMH > 200d]', (r0, a0), 0.)

best = ispick(cands)
_nxt = IXP.searchsorted(ENT.index, side='right')                     # first ix day after each entry
ntr = lambda L: int(sum(L.iloc[p] > 1e-9 for p in _nxt if p < len(ix)))   # cycles the variant actually traded
final('SMH weekly put', best, trades=ntr(best[2]['L']) if best else None)
passes(cands)
margin_ref('SMH 0.20-delta put [SMH > 200d]', (r0, a0), 0.)
margin_ref('SMH put spread 0.20/0.05 matched delta [SMH > 200d]', SPR['put spread 0.20/0.05 matched delta'], 0., xs=(.5, 1.))
