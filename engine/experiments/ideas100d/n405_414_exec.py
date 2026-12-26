"""Global ideas 405-414 (engine/reports/new_ideas_2026-12-27.md, execution, cost and tax), 2026-12-27, on the main weights w0
(dh.py: 60.3 / 2.66 / -12.4). Sections (SEC env, comma list):
  405 stack resize no-trade band: the stack grows only when the target exceeds the held size by > band x held (shrinks are forced:
      gross <= 100%); per-ticket fee; whole-contract rounding (QQQ contract = 100 x QQQ close) at $250k / $1M accounts
  406 stack sized on Friday only: held for the week, overlays cut pro rata to the cash left; and "shrink any day, grow on Friday"
  407 shares-leg swing entry at 15:50 of the pullback day instead of the next open (bars5m 15:45 bar close; Polygon fetch if missing)
  408 buyback day trade by spread bucket: Abdi-Ranaldo close-high-low spread over the 21 sessions before filing (no stock quote
      history on disk); skip names > 20 bp, or charge each name its own estimate instead of the flat 10 bp
  409 Canadian tax-loss sale: in the 5th-last session of each year close shares-leg trades down > 5%; pre-tax cost and the value
      of the deduction one year earlier (capital gains half-included, 53.31% top Quebec rate -> 26.7% effective)
  412 BTC legs traded in IBIT at 15:50 vs the close (MOC): signed 15:50 -> close move on days the BTC position changes
  413 stack calendars filled at 0.68 of the spread instead of mid (stack_cal_fill.csv drag, live sizes c3 a1 m1, scaled like the
      stack swap in bh.py)
  414 doubled cost assumptions on VIX/VIX3M > 1.05 gate days (stack resize, buyback, BTC legs, shares leg, the stack's put sales)
Usage: SEC=405,406 deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n405_414_exec.py"""
import os, glob
exec(open('engine/experiments/ideas100d/dh.py').read())
import engine.data as DA
SEC = os.environ.get('SEC', '405,406,407,408,409,412,413,414').split(',')
Ov0, Av0, Gv0 = O0.to_numpy(float), A0.to_numpy(float), np.asarray(G0, float)
USE = Av0 @ w0; TGT = np.clip(1 - USE, 0, 1); OVR = Ov0 @ w0
yrs_ = (ix[-1] - ix[0]).days / 365.25


def evh(h, cost=2e-4, fee=0., ov=None, G=None):
    h = np.asarray(h, float); dh_ = np.abs(np.diff(h, prepend=h[0]))
    return pd.Series((OVR if ov is None else ov) + h * (Gv0 if G is None else G) - dh_ * cost - (dh_ > 1e-9) * fee, ix)


def chg(h):
    h = np.asarray(h, float); n = (np.abs(np.diff(h, prepend=h[0])) > 1e-9).sum(); return n, n / yrs_


def cbars(t):
    fs = glob.glob(f'engine/.cache/bars/{t}_*_*.parquet')
    if not fs: return None
    df = pd.read_parquet(max(fs, key=lambda f: (f.rsplit('_', 1)[1], -len(f))))
    df.index = pd.to_datetime(df.index).normalize()
    return df[~df.index.duplicated()].sort_index()


def p1550(t, d):
    try:
        b = DA.bars_5m(t, str(pd.Timestamp(d).date()))
    except Exception:
        return np.nan
    if b is None or b.empty: return np.nan
    tt = pd.to_datetime(b.index).strftime('%H:%M')
    return float(b.close[tt == '15:45'].iloc[0]) if '15:45' in tt else np.nan


print(f"evaluator check: daily resize vs EB max abs diff {(evh(TGT) - EB).abs().max():.1e}")
n0, y0 = chg(TGT); print(f"daily resize: stack size changes {n0} days ({y0:.0f}/yr)")

# ---------------------------------------------------------------- 405
if '405' in SEC:
    print("\n== 405 stack resize no-trade band (grow only when target > held x (1 + band); shrink forced)")

    def band(b):
        h = np.empty(len(ix)); h[0] = TGT[0]
        for t in range(1, len(ix)):
            p = h[t - 1]
            h[t] = TGT[t] if (TGT[t] < p or TGT[t] - p > b * max(p, 1e-6)) else p
        return h
    for b in (.05, .10, .15, .30):
        h = band(b); n, y = chg(h)
        for cost, fee in ((2e-4, 0.), (2e-4, .5e-4), (5e-4, .5e-4)):
            dsum(f"405 band {b:.0%}, {cost * 1e4:.0f} bp/unit + {fee * 1e4:.1f} bp/ticket ({y:.0f} tickets/yr vs {y0:.0f})", evh(h, cost, fee))
    for cost, fee in ((2e-4, .5e-4), (5e-4, .5e-4)):
        dsum(f"405 daily, {cost * 1e4:.0f} bp/unit + {fee * 1e4:.1f} bp/ticket", evh(TGT, cost, fee))
    qb = DA.bars('QQQ'); qb.index = pd.to_datetime(qb.index).normalize()
    qq_ = qb.close.astype(float).reindex(ix).ffill().bfill().to_numpy()
    print(f"  QQQ closes: NaN {np.isnan(qq_).sum()}, range {np.nanmin(qq_):.0f}-{np.nanmax(qq_):.0f}")
    for acct in (250e3, 1e6):
        nc = acct / (100 * qq_)
        for b in (0., .15):
            hb = band(b) if b else TGT
            ncon = np.floor(hb * nc + 1e-9)                           # whole contracts, never above the target (gross <= 100%)
            h = ncon / nc; dn = np.abs(np.diff(ncon, prepend=ncon[0]))  # the held fraction drifts with price: costs only on count changes
            y = (dn > 0).sum() / yrs_
            e = pd.Series(OVR + h * Gv0 - dn / nc * 2e-4 - (dn > 0) * .5e-4, ix)
            print(f"  whole contracts ${acct / 1e3:.0f}k band {b:.0%}: mean held / target {h.mean() / max(hb.mean(), 1e-9):.3f}, "
                  f"contracts {nc.min():.1f}-{nc.max():.1f} for a full stack")
            dsum(f"405 whole contracts ${acct / 1e3:.0f}k, band {b:.0%} ({y:.0f} tickets/yr)", e)
            e2 = pd.Series(OVR + hb * Gv0 - np.abs(np.diff(hb, prepend=hb[0])) * 2e-4, ix)
            dsum(f"405   control: same band, fractional size, no ticket fee", e2)

# ---------------------------------------------------------------- 406
if '406' in SEC:
    print("\n== 406 stack sized on Friday only (overlays cut pro rata to the cash left)")
    fri = np.r_[False, (ix[1:].isocalendar().week.to_numpy() != ix[:-1].isocalendar().week.to_numpy())]   # first session of a week
    h = np.empty(len(ix)); h[0] = TGT[0]
    for t in range(1, len(ix)): h[t] = TGT[t - 1] if fri[t] else h[t - 1]     # Friday's target, held from Monday
    f = np.where(USE > 1e-9, np.minimum(1, (1 - h) / np.maximum(USE, 1e-9)), 1.)
    n, y = chg(h)
    print(f"  weekly: overlays cut on {(f < .999).mean():.0%} of days, mean cut on those days {1 - f[f < .999].mean():.0%}; changes {y:.0f}/yr")
    dsum("406 weekly only (Friday size, overlays cut)", evh(h, ov=f * OVR))
    h2 = np.empty(len(ix)); h2[0] = TGT[0]
    for t in range(1, len(ix)): h2[t] = TGT[t] if (fri[t] or TGT[t] < h2[t - 1]) else h2[t - 1]
    n, y = chg(h2)
    dsum(f"406 shrink any day, grow on the weekly roll only ({y:.0f} changes/yr)", evh(h2))

# ---------------------------------------------------------------- 407
if '407' in SEC:
    print("\n== 407 shares-leg entry at 15:50 of the pullback day vs the next open")
    Tk = TT[k].reset_index(drop=True); Tk['d_in'] = pd.to_datetime(Tk.d_in)
    rows, fetched = [], 0
    for r in Tk.itertuples():
        j = ix.searchsorted(r.d_in)
        if j == 0 or j >= len(ix) or ix[j] != r.d_in: continue
        di = ix[j - 1]; b = cbars(r.t)
        if b is None or di not in b.index or r.d_in not in b.index: continue
        had = os.path.exists(f'engine/.cache/bars5m/{r.t}/{di.date()}.parquet')
        p = p1550(r.t, di); fetched += not had
        rows.append(dict(t=r.t, di=di, d_in=r.d_in, p=p, c=float(b.close[di]), o=float(b.open[r.d_in])))
    X = pd.DataFrame(rows).dropna()
    X['x'] = X.o / X.p - 1; X['cx'] = X.c / X.p - 1
    print(f"  taken trades {len(Tk)}, with a 15:50 price {len(X)} (Polygon 5m days fetched {fetched})")
    for nm, m in (('all', X.d_in >= '1900'), ('IS', X.d_in < '2024'), ('OOS', X.d_in >= '2024')):
        x = X.x[m]
        print(f"    {nm:3s} n {len(x)}: next open vs 15:50 mean {x.mean():+.2%} median {x.median():+.2%} (positive = the 15:50 buy is cheaper); "
              f"close below 15:50 on {(X.cx[m] < 0).mean():.0%}; |x| mean {x.abs().mean():.2%}")
    xs = X.x.sort_values()
    print(f"    10 largest gains from 15:50: {', '.join(f'{v:+.1%}' for v in xs.tail(10)[::-1])}; without them mean {xs.iloc[:-10].mean():+.2%}")
    print(f"    15:50 price above the close (the close trigger might not hold at 15:50): {(X.cx < 0).sum()} of {len(X)}")
    add = pd.Series(.5 * .1 * X.groupby('d_in').x.sum(), dtype=float).reindex(ix).fillna(0)
    dsum("407 shares leg bought at 15:50 of the pullback day", ext("407", {}, [], refit=False,
         Omod={'shares': O0['shares'] + add}, Amod={'shares': A0['shares']})[0])

# ---------------------------------------------------------------- 408
if '408' in SEC:
    print("\n== 408 buyback day trade by estimated spread (Abdi-Ranaldo, 21 sessions before filing)")
    E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
    E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc']).reset_index(drop=True)
    spy = DA.bars('SPY'); spy.index = pd.to_datetime(spy.index).normalize()
    E['td'] = ix[np.minimum(ix.searchsorted(E.filed) + 1, len(ix) - 1)]
    E = E[E.filed >= ix[0] - pd.Timedelta(days=5)].reset_index(drop=True)
    E['x'] = E.oc + (spy.close / spy.open - 1).reindex(E.td).values - .001 - bill.reindex(E.td).values

    def ar(t, d):
        b = cbars(t)
        if b is None: return np.nan
        b = b[b.index < d].tail(22)
        if len(b) < 15: return np.nan
        c, eta = np.log(b.close.astype(float)), (np.log(b.high.astype(float)) + np.log(b.low.astype(float))) / 2
        s2 = 4 * (c - eta) * (c - eta.shift(-1))
        return float(np.sqrt(max(s2.iloc[:-1].mean(), 0)))
    E['sp'] = [ar(t, d) for t, d in zip(E.ticker, E.filed)]
    print(f"  events {len(E)}, with a spread estimate {E.sp.notna().sum()}; estimate median {E.sp.median() * 1e4:.0f} bp, p75 {E.sp.quantile(.75) * 1e4:.0f}, "
          f"p90 {E.sp.quantile(.9) * 1e4:.0f}")
    bk = pd.cut(E.sp, [-1, .001, .002, .005, 1], labels=['<=10bp', '10-20bp', '20-50bp', '>50bp'])
    for lb, g in E.groupby(bk, observed=True):
        print(f"    {lb:8s} n {len(g):3d} (IS {(g.td < '2024').sum()}, OOS {(g.td >= '2024').sum()}): mean {g.x.mean():+.2%} median {g.x.median():+.2%} "
              f"win {(g.x > 0).mean():.0%}; IS {g.x[g.td < '2024'].mean():+.2%} OOS {g.x[g.td >= '2024'].mean():+.2%}; mcap median ${g.mcap.median() / 1e9:.1f}B")

    def bbmod(mult, xx):
        d = E.assign(m=mult, xx=xx).groupby('td')
        o = O0['buyback'] + d.apply(lambda g: (g.m * g.xx - g.x).sum() / len(g)).reindex(ix).fillna(0)
        a = A0['buyback'] * d.m.mean().reindex(ix).fillna(1.)
        return o, a
    spf = E.sp.fillna(E.sp.median())
    for lbl, mult, xx in (('skip > 20 bp', np.where(spf > .002, 0., 1.), E.x), ('skip > 50 bp', np.where(spf > .005, 0., 1.), E.x),
                          ('own spread as cost (min 10 bp)', np.ones(len(E)), E.x + .001 - np.maximum(spf, .001)),
                          ('own spread cost, skip > 20 bp', np.where(spf > .002, 0., 1.), E.x + .001 - np.maximum(spf, .001))):
        o, a = bbmod(mult, xx)
        e = pd.Series(Ov0 @ w0 + W['buyback'] * (o - O0['buyback']).to_numpy(), ix)
        use = Av0 @ w0 + W['buyback'] * (a - A0['buyback']).to_numpy(); s = np.clip(1 - use, 0, 1)
        e = e + s * Gv0 - np.abs(np.diff(s, prepend=s[0])) * 2e-4
        dsum(f"408 {lbl} (events kept {int((np.asarray(mult) > 0).sum())})", pd.Series(e, ix))

# ---------------------------------------------------------------- 409
if '409' in SEC:
    print("\n== 409 tax-loss sale of shares-leg trades down > 5% in the 5th-last session of the year")
    Mk_ = M[k].copy(); Tk = TT[k].reset_index(drop=True); Mm = Mk_.copy(); ev_ = []
    for y in sorted(set(ix.year))[:-1]:
        t5 = np.flatnonzero(ix.year == y)[-5]
        for i in range(len(Mm)):
            row = Mk_[i]
            if not (row[:t5 + 1] != 0).any() or not (row[t5 + 1:] != 0).any(): continue
            r5 = row[:t5 + 1].sum() / .1
            if r5 < -.05:
                rest = row[t5 + 1:].sum() / .1
                Mm[i, t5 + 1:] = 0; Mm[i, t5] -= .1 * 5e-4               # sell at the close, 5 bp
                ev_.append(dict(y=y, t=Tk.t[i], r5=r5, rest=rest))
    V = pd.DataFrame(ev_)
    print(f"  trades sold {len(V)} ({V.groupby('y').size().to_dict() if len(V) else {}}); loss at the sale mean {V.r5.mean():+.1%}; "
          f"what the rest of the trade then made: mean {V.rest.mean():+.1%}, median {V.rest.median():+.1%}, win {(V.rest > 0).mean():.0%}" if len(V) else "  no trades")
    if len(V):
        nop0, nop1 = (Mk_ != 0).sum(0), (Mm != 0).sum(0)
        Osh = O0['shares'] + .5 * (Mm - Mk_).sum(0) - (nop1 - nop0) / 20 * bill
        Ash = A0['shares'] + (nop1 - nop0) / 20
        e = run("409 tax-loss sale (pre-tax)", Om2={'shares': Osh}, Am2={'shares': Ash})
        per = .05 * W['shares']                                         # equity per trade
        dedu = (per * V.r5.abs() * .2667).groupby(V.y).sum()
        rr = (1 + bill).groupby(ix.year).prod() - 1
        tv = (dedu * rr.reindex(dedu.index).values).sum() / yrs_
        print(f"  tax: deduction moved one year earlier, total {dedu.sum():.2%} of equity over {len(dedu)} years; value at the T-bill "
              f"rate {tv * 100:.3f} CAGR points per year (the loss is deducted either way: gains every year)")

# ---------------------------------------------------------------- 412
if '412' in SEC:
    print("\n== 412 BTC legs in IBIT: 15:50 vs the close (MOC)")
    Bq = pd.read_parquet('engine/.cache/btc_legs.parquet').reindex(ix).fillna(0)
    pos = sum(W[c] * Bq['pos ' + c] for c in BL); dp = pos.diff().fillna(0)
    ib = cbars('IBIT'); ib = ib[ib.index >= '2024-01-12']
    days = [d for d in dp.index[dp.abs() > 1e-6] if d in ib.index]
    print(f"  BTC position change days since IBIT listed {len(days)} (of {(dp.abs() > 1e-6).sum()} overall)")
    rows = []
    for d in days:
        p = p1550('IBIT', d)
        if np.isfinite(p): rows.append((d, p, float(ib.close[d]), float(dp[d])))
    X = pd.DataFrame(rows, columns=['d', 'p', 'c', 'dp']).set_index('d')
    X['slip'] = np.sign(X.dp) * (X.p / X.c - 1)                       # > 0: the 15:50 order pays more than the close
    print(f"  days with a 15:50 price {len(X)}; signed 15:50 vs close (+ = 15:50 worse): mean {X.slip.mean() * 1e4:+.1f} bp, median "
          f"{X.slip.median() * 1e4:+.1f} bp, |15:50 - close| mean {X.slip.abs().mean() * 1e4:.1f} bp, p90 {X.slip.abs().quantile(.9) * 1e4:.1f} bp")
    w_ = X.dp.abs() / X.dp.abs().sum()
    print(f"  size-weighted signed mean {(w_ * X.slip).sum() * 1e4:+.1f} bp; by year " + ", ".join(
        f"{y}: {g.slip.mean() * 1e4:+.1f} bp (n {len(g)})" for y, g in X.groupby(X.index.year)))
    imp = (X.dp.abs() * X.slip).sum() / ((ix[-1] - pd.Timestamp('2024-01-12')).days / 365.25)
    print(f"  effect on the main: {imp * 100:+.3f} CAGR points per year (15:50 instead of MOC, plus ~1 bp half-spread on IBIT)")

# ---------------------------------------------------------------- 413
if '413' in SEC:
    print("\n== 413 stack calendars at 0.68 of the spread (stack_cal_fill.csv drag applied to the rerun stack)")
    fp = 'engine/.cache/stack_cal_fill.csv'
    if not os.path.exists(fp): fp = '/tmp/stack_cal_fill.csv'
    Q = pd.read_csv(fp, index_col=0, parse_dates=True).pct_change().fillna(0).reindex(ix).fillna(0)
    mid = Q['A+3D c3 a1.0 m1 vix>13 mid']; f5 = Q['A+3D c3 a1.0 m1 vix>13 fill 0.50']; f1 = Q['A+3D c3 a1.0 m1 vix>13 fill 1.00']
    for ph, d in (('0.50', f5 - mid), ('0.68', (f5 - mid) + (f1 - f5) * .36), ('1.00', f1 - mid)):
        G = (G0 + CC_ * d).to_numpy()
        print(f"  stack alone drag phi {ph}: {d.sum() * 100:+.1f}% summed, {(d.sum() / yrs_) * 100:+.2f} points/yr")
        dsum(f"413 calendars at {ph} of the spread", evh(TGT, G=G))

# ---------------------------------------------------------------- 414
if '414' in SEC:
    print("\n== 414 doubled costs on VIX/VIX3M > 1.05 gate days")
    g = VG.reindex(ix).fillna(False).to_numpy(bool)
    print(f"  gate days {g.sum()} ({g.mean():.0%}); IS {g[IS].sum()}, OOS {g[~IS].sum()}")
    Bq = pd.read_parquet('engine/.cache/btc_legs.parquet').reindex(ix).fillna(0)
    ds = np.abs(np.diff(TGT, prepend=TGT[0]))
    Tk = TT[k]; ent = pd.to_datetime(Tk.d_in).value_counts().reindex(ix).fillna(0).to_numpy()
    ext_ = pd.to_datetime(Tk.d_out).value_counts().reindex(ix).fillna(0).to_numpy()
    fri = ix.weekday == 4
    parts = {
        'stack resize 2 bp': ds * 2e-4,
        'buyback 10 bp round trip': W['buyback'] * 1e-3 * A0['buyback'].to_numpy(),
        'BTC legs 30 bp per change': sum(W[c] * 3e-3 * Bq['pos ' + c].diff().abs().fillna(0).to_numpy() for c in BL),
        'shares leg 5 bp per side': W['shares'] * .05 * 5e-4 * (ent + ext_),
        "stack's Friday put sale 3.4 bp of strike (90th pct half-spread)": TGT * 3.4e-4 * fri,
    }
    tot = np.zeros(len(ix))
    for nm, v in parts.items():
        v = np.where(g, v, 0.); tot += v
        print(f"    extra {nm}: {v.sum() * 100:.2f}% summed ({v.sum() / yrs_ * 100:.3f} points/yr)")
        dsum(f"414 doubled on gate days: {nm[:30]}", EB - v)
    dsum("414 all doubled on gate days", EB - tot)
    dsum("414 all doubled every day (upper bound)", EB - sum(parts.values()))
