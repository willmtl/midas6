"""Global ideas 382-387 (engine/reports/new_ideas_2026-12-27.md, capital efficiency without margin), 2026-12-27.
Frame: main strategy at the main weights w0 on the rerun live stack (dh.py; baseline EB 60.3 / 2.66 / -12.4).
  382 funding order: the stack's non-wheel part (put spreads + calendars, = 'A+3D take 4x, wait' minus 'wheel alone' in
      n0102_stack_base.csv) stays at full size until overlays use > 85%; the wheel shrinks by the extra debit (d = 4% / 8%
      of stack equity) so gross capital is unchanged.
  383 on Fridays with overlay use > 50% (prior close) and the wheel flat (no assigned shares, n100c_wheel_base.csv), the
      weekly 0.20-delta cash-secured put is replaced by a 0.20 / 0.05 put credit spread with max loss = the put's capital.
      QQQ chain_1550 cycles (puts.cycles), settled on the unadjusted close.
  384 shares-leg trades via the 0.80-delta ~60 DTE call (chain_1550), same entry / exit, only when the call's bid-ask
      < 2% of mid; buy at the ask, marked at mid, sold at the bid; freed capital goes to the stack.
  385 buyback day trade via the 0.80-delta nearest-week call: chain5m 09:35 ask -> 15:50 bid.
  386 0.30-delta weekly covered calls on open shares-leg trades on Fridays with overlay use > 70% (chain_1550; bid in,
      ask out at trade exit or intrinsic at expiry).
  387 realism: no bills on cash released by an overlay sale on its settlement day.
Usage: deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n382_387_capital.py"""
import os, glob
exec(open('engine/experiments/ideas100d/dh.py').read())
SEC = os.environ.get('SEC', '382,383,384,385,386,387').split(',')
U0 = USE0; s0 = (1 - U0).clip(0, 1)
print(f"\noverlay use at main weights: median {U0.median():.2f}, > 0.5 on {(U0 > .5).mean():.0%} of days, > 0.7 {(U0 > .7).mean():.0%}, "
      f"> 0.85 {(U0 > .85).mean():.0%}, max {U0.max():.2f}")
EC = pd.read_csv('engine/.cache/studies/n0102_stack_base.csv', index_col=0, parse_dates=True)
Ec, Ew = EC[K_], EC['wheel alone']
WL = pd.read_csv('engine/.cache/studies/n100c_wheel_base.csv', index_col=0, parse_dates=True)


def civ(S, K, T, c, r):                                           # call IV by bisection, call delta
    lo, hi = np.full(len(c), 1e-3), np.full(len(c), 4.)
    for _ in range(40):
        m = (lo + hi) / 2; fz = _bsc(S, K, T, m, r) - c
        hi = np.where(fz > 0, m, hi); lo = np.where(fz > 0, lo, m)
    v = (lo + hi) / 2
    return v, P.bsp(S, K, T, v, r)[1] + 1


def nxt(d):                                                       # session on or after d
    return ix[min(ix.searchsorted(pd.Timestamp(d)), len(ix) - 1)]


def prv(d):                                                       # session on or before d
    return ix[max(ix.searchsorted(pd.Timestamp(d), 'right') - 1, 0)]


_CH = {}


def chain(t, y0, y1):
    key = (t, y0, y1)
    if key not in _CH:
        try:
            c = P.load(t, 'chain_1550', range(y0, y1 + 1))
        except Exception:
            c = None
        if c is not None:
            c = c[c.right == 'C'].copy(); c['date'] = pd.to_datetime(c.date).dt.normalize()
            c['expiration'] = pd.to_datetime(c.expiration).dt.normalize(); c['mid'] = (c.bid + c.ask) / 2
            c = c.drop_duplicates(['date', 'expiration', 'strike'], keep='last').reset_index(drop=True)
        _CH.clear(); _CH[key] = c
    return _CH[key]


UCL = {}


def ucl(t):
    if t not in UCL:
        s = P.px(t, 'close'); UCL[t] = None if s is None else s.set_axis(pd.to_datetime(s.index).normalize())
    return UCL[t]


# ---------------------------------------------------------------- 382
if '382' in SEC:
    print("\n== 382 funding order: calendars / put spreads kept full until overlays use > 85%, wheel shrinks first")
    rC = ((Ec.diff() - Ew.diff()) / Ec.shift()).reindex(ix).fillna(0)
    Cs = CC_ * rC; Ws = G0 - Cs
    for nm, z in (('stack (G0)', G0), ('  wheel part', Ws), ('  spreads + calendars part', Cs)):
        a = stats(z); print(f"    {nm:28s} excess CAGR {cagr(z + bill):6.1%} Sharpe {a['s']:.2f} | IS Sharpe {a['si']:.2f} OOS {a['so']:.2f}")
    for th in (.85, .70):
        for d in (.04, .08):
            cw = pd.Series(np.minimum(np.where(U0 <= th, 1., s0 / (1 - th)), 1.), ix)
            ww = (s0 - (cw - s0) * d).clip(lower=0)
            xc = (cw - s0) * Cs; xw = (ww - s0) * Ws
            cst = (ww.diff().abs().fillna(0) - s0.diff().abs().fillna(0)) * 2e-4
            e = EB + xc + xw - cst
            print(f"  th {th:.2f} debit {d:.0%}: extra spread/calendar size mean {(cw - s0).mean():.2f} (max {(cw - s0).max():.2f}); "
                  f"wheel cut mean {(s0 - ww).mean():.3f}; days with extra size {(cw > s0 + 1e-9).sum()}; "
                  f"extra P&L spreads/calendars {xc.sum():+.2%}, wheel {xw.sum():+.2%}, cost {-cst.sum():+.2%}")
            print("    top-5 drawdowns " + ", ".join(f"{c:+.1%}" for _, _, c in dd_eps(e)))
            dsum(f"382 th {th:.2f} debit {d:.0%}", e)
            if d == .04:
                dsum(f"382 th {th:.2f} control: spread/calendar add only", EB + xc)
                dsum(f"382 th {th:.2f} control: wheel cut only", EB + xw - cst)
                # fill haircut: stack_cal_fill.md (live c3): calendars cost 3.8 CAGR points a year at half spread, 7.6 at natural
                # vs mid marks; charge that drag on the EXTRA calendar size only (the baseline keeps its own mid booking)
                for nmh, dr in (('half-spread', .038), ('natural', .076)):
                    dg = (cw - s0) * CC_ * dr / 252
                    dsum(f"382 th {th:.2f} debit 4%, calendars at {nmh} fills", e - dg)
                x = xc + xw - cst
                for y in sorted(set(ix.year)):
                    m = ix.year == y; print(f"      {y}: extra {x[m].sum():+.2%}", end='')
                print()

# ---------------------------------------------------------------- 383
if '383' in SEC:
    print("\n== 383 put credit spread 0.20 / 0.05 on overlay-heavy Fridays (wheel flat), max loss = the put's capital")
    cy = P.cycles('QQQ'); rows = []
    for d, c in cy.groupby('date'):
        a = c.loc[(c.delta.abs() - .20).abs().idxmin()]; b = c.loc[(c.delta.abs() - .05).abs().idxmin()]
        if b.strike >= a.strike: continue
        wd = a.strike - b.strike; loss = min(max(a.strike - a.ST, 0), wd)
        rr = dict(date=d, exp=a.expiration, wd=wd / a.S)
        for phi in (0, .5):
            hs = phi * ((a.ask - a.bid) + (b.ask - b.bid)) / 2
            cr = a.mid - b.mid - hs; ml = wd - cr
            rr[f'sp{phi}'] = (cr - loss) / ml
            rr[f'csp{phi}'] = (a.mid - phi * (a.ask - a.bid) / 2 - max(a.strike - a.ST, 0)) / a.strike
        rows.append(rr)
    SP = pd.DataFrame(rows).set_index('date')
    print(f"    weeks {len(SP)}; spread width median {SP.wd.median():.1%} of spot; per week (mid): spread mean {SP.sp0.mean():+.2%} "
          f"median {SP.sp0.median():+.2%} worst {SP.sp0.min():+.1%}, losing weeks {(SP.sp0 < 0).mean():.0%}; "
          f"put mean {SP.csp0.mean():+.3%} worst {SP.csp0.min():+.1%}")
    fw = (Ew.clip(upper=208627) / Ec).reindex(ix).ffill().fillna(1)
    held = WL['held'].reindex(ix).ffill().fillna(0)
    Up = U0.shift(1).fillna(0)
    for th in (.5, .3, .0):
        for phi in (0, .5):
            x = pd.Series(0., ix); n = 0; wl = []
            for d, r in SP.iterrows():
                d = pd.Timestamp(d)
                if d not in ix or Up[d] <= th or held[d] > 0: continue
                k_ = s0[d] * fw[d] * CC_[d]; x[prv(r.exp)] += k_ * (r[f'sp{phi}'] - r[f'csp{phi}']); n += 1
                wl.append(k_ * r[f'sp{phi}'])
            e = EB + x
            print(f"  th {th:.1f} fills {'mid' if phi == 0 else 'half spread'}: {n} weeks switched; worst week spread "
                  f"{min(wl) if wl else 0:+.2%} of equity (put would have lost {x.min():+.2%} more/less); "
                  f"stack weekly worst base {EB.rolling(5).sum().min():+.1%} new {e.rolling(5).sum().min():+.1%}")
            dsum(f"383 th {th:.1f} {'mid' if phi == 0 else 'half-spread'}", e)

# ---------------------------------------------------------------- 384 / 386 shares-leg trades with chain_1550
TK = TT[k].copy(); TK['i'] = np.flatnonzero(k)
TK['d_in'] = pd.to_datetime(TK.d_in); TK['d_out'] = pd.to_datetime(TK.d_out)
TK = TK.sort_values('t')
if '384' in SEC:
    print("\n== 384 shares-leg trades via the 0.80-delta ~60 DTE call (bid-ask < 2% of mid at entry)")
    for LIM in (.02, .05):
        print(f"  -- entry bid-ask limit {LIM:.0%}")
        out = []; dO = {(n, f): pd.Series(0., ix) for n in ('1x', 'dm') for f in ('free', 'nofree')}; dA = {n: pd.Series(0., ix) for n in ('1x', 'dm')}
        skip = dict(nochain=0, noexp=0, wide=0, nomark=0)
        for r in TK.itertuples():
            cl = ucl(r.t); c = chain(r.t, r.d_in.year, r.d_out.year) if os.path.isdir(f'engine/.cache/chain_1550/{r.t}') else None
            if c is None or cl is None or r.d_in not in cl.index: skip['nochain'] += 1; continue
            S = float(cl[r.d_in]); z = c[c.date == r.d_in].copy(); z['dte'] = (z.expiration - z.date).dt.days
            z = z[(z.dte >= 40) & (z.dte <= 90) & (z.bid > 0) & (z.ask > z.bid) & (z.strike < S)]
            if z.empty: skip['noexp'] += 1; continue
            z = z[z.dte == z.dte.iloc[(z.dte - 60).abs().argmin()]].copy()
            T = z.dte.values / 365; rr = np.full(len(z), float(P.TB.reindex([r.d_in], method='ffill').fillna(0).iloc[0] * 252))
            z['iv'], z['delta'] = civ(np.full(len(z), S), z.strike.values, T, z.mid.values, rr)
            z = z[(z.iv > .02) & (z.iv < 3)]
            if z.empty: skip['noexp'] += 1; continue
            z = z.reset_index(drop=True); q = z.loc[(z.delta - .80).abs().idxmin()]
            ba = (q.ask - q.bid) / q.mid
            if ba >= LIM: skip['wide'] += 1; out.append(dict(t=r.t, d=r.d_in, ba=ba, used=False)); continue
            mk = c[(c.expiration == q.expiration) & (c.strike == q.strike)].set_index('date')
            days = ix[(ix > r.d_in) & (ix <= r.d_out)]
            if r.d_out not in mk.index or not len(days): skip['nomark'] += 1; out.append(dict(t=r.t, d=r.d_in, ba=ba, used=False)); continue
            V = mk.mid.reindex(days).ffill().bfill(); V[r.d_out] = mk.bid[r.d_out]
            V = pd.concat([pd.Series([q.ask], [r.d_in]), V])
            pc = V.astype(float).diff().dropna() / S                                  # per share notional, daily
            sp = pd.Series(M[r.i], ix)                                  # shares path, 10% per trade
            sp = sp / .1; act = sp != 0
            ext_ = (q.ask - max(S - q.strike, 0)) / S
            for n, u in (('1x', 1.), ('dm', 1 / q.delta)):
                fr = 1 - u * q.ask / S                                   # freed share of the slot (negative = uses more)
                for f in ('free', 'nofree'):
                    dO[(n, f)] = dO[(n, f)].astype(float).add(.05 * (u * pc - sp[days]), fill_value=0)
                    if f == 'free': dO[(n, f)] += .05 * fr * bill * act
                dA[n] -= .05 * fr * act
            out.append(dict(t=r.t, d=r.d_in, ba=ba, used=True, delta=q.delta, dte=q.expiration - r.d_in, prem=q.ask / S, ext=ext_,
                            call=pc.sum(), dm=pc.sum() / q.delta, sh=float(sp[days].sum()), r=r.r))
        X = pd.DataFrame(out); U_ = X[X.used] if len(X) else X
        print(f"    trades {len(TK)}; skipped {skip}; liquid enough and marked: {len(U_)} (IS {(U_.d < '2024').sum()}, OOS {(U_.d >= '2024').sum()})")
        if len(X): print(f"    entry bid-ask of the 0.80-delta call: median {X.ba.median():.1%}, share < 2%: {(X.ba < .02).mean():.0%}")
        if len(U_):
            print(f"    used calls: delta median {U_.delta.median():.2f}, premium median {U_.prem.median():.1%} of spot, extrinsic at the ask "
                  f"median {U_.ext.median():.2%} (mean {U_.ext.mean():.2%}); per trade call (1 per share) {U_.call.mean():+.2%} vs shares "
                  f"{U_.sh.mean():+.2%} (median diff {(U_.call - U_.sh).median():+.2%}); delta-matched {U_.dm.mean():+.2%}")
            print(U_[['t', 'd', 'delta', 'prem', 'ext', 'call', 'dm', 'sh']].round(4).to_string())
        for n in ('1x', 'dm'):
            for f in ('nofree', 'free'):
                Om = {'shares': (O0['shares'] + dO[(n, f)]).astype(float)}; Am = {'shares': (A0['shares'] + (dA[n] if f == 'free' else 0)).astype(float)}
                e = run(f"384 ba<{LIM:.0%} calls {'1 per share' if n == '1x' else 'delta-matched'}, {'freed capital to stack' if f == 'free' else 'no capital freed'}",
                        Om2=Om, Am2=Am)
                if f == 'free': print(f"    max overlay use {(pd.DataFrame(Am | {c: A0[c] for c in COLS if c != 'shares'})[COLS].to_numpy() @ w0).max():.0%}")

if '386' in SEC:
    print("\n== 386 0.30-delta weekly covered calls on shares-leg trades on Fridays with overlay use > 70%")
    Up = U0.shift(1).fillna(0)
    for th in (.7, .5, -1):
        dO = pd.Series(0., ix); nc = 0; rs = []
        for r in TK.itertuples():
            fr = [d for d in ix[(ix > r.d_in) & (ix < r.d_out)] if d.weekday() == 4 and Up[d] > th]
            if not fr or not os.path.isdir(f'engine/.cache/chain_1550/{r.t}'): continue
            cl = ucl(r.t); c = chain(r.t, r.d_in.year, r.d_out.year)
            if c is None or cl is None: continue
            busy = pd.Timestamp('1900-01-01')
            for d in fr:
                if d <= busy or d not in cl.index: continue
                S = float(cl[d]); z = c[c.date == d].copy(); z['dte'] = (z.expiration - z.date).dt.days
                z = z[(z.dte >= 5) & (z.dte <= 9) & (z.bid > 0) & (z.strike > S)]
                if z.empty: continue
                z = z[z.dte == z.dte.iloc[(z.dte - 7).abs().argmin()]].copy()
                T = z.dte.values / 365; rr = np.zeros(len(z))
                z['iv'], z['delta'] = civ(np.full(len(z), S), z.strike.values, T, z.mid.values, rr)
                z = z.reset_index(drop=True); q = z.loc[(z.delta - .30).abs().idxmin()]
                if q.expiration <= r.d_out or q.expiration > ix[-1]:
                    ed = prv(q.expiration); cost = max(float(cl.reindex(cl.index[cl.index <= q.expiration]).iloc[-1]) - q.strike, 0)
                else:
                    ed = r.d_out; m_ = c[(c.date == r.d_out) & (c.expiration == q.expiration) & (c.strike == q.strike)]
                    cost = float(m_.ask.iloc[0]) if len(m_) else max(float(cl.get(r.d_out, S)) - q.strike, 0) + q.ask - q.bid
                pnl = (q.bid - cost) / S; dO[ed] += .05 * pnl; nc += 1; rs.append(pnl); busy = q.expiration
        print(f"  overlay use > {th:.1f}: {nc} calls sold, per call {np.mean(rs) if rs else 0:+.2%} mean / {np.median(rs) if rs else 0:+.2%} median of spot")
        if nc: run(f"386 covered calls when overlay use > {th:.1f}", Om2={'shares': O0['shares'] + dO})

# ---------------------------------------------------------------- 385
if '385' in SEC:
    print("\n== 385 buyback day trade via the 0.80-delta nearest-week call (chain5m 09:35 ask -> 15:50 bid)")
    sess = ix
    E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
    E = E[(E.sz >= .05) & (E.mcap >= 1e9)].dropna(subset=['oc']).copy()
    spy = P.px('SPY', None); spy.index = pd.to_datetime(spy.index).normalize()
    E['td'] = sess[np.minimum(sess.searchsorted(E.filed) + 1, len(sess) - 1)]
    E['raw'] = E.oc + (spy.close / spy.open - 1).reindex(E.td).values
    bb = (E.raw - .001).groupby(E.td).mean().reindex(ix).fillna(0)
    print(f"    rebuilt buyback stream vs O0['buyback']: corr {np.corrcoef(bb, O0['buyback'])[0, 1]:.3f}, sums {bb.sum():+.2f} / {O0['buyback'].sum():+.2f}")
    res = []
    for r in E.itertuples():
        fs = []
        for f_ in glob.glob(f'engine/.cache/chain5m/{r.ticker}/*.parquet'):
            a, b = os.path.basename(f_)[:-8].split('_')[:2]
            if a <= r.td.strftime('%Y%m%d') < b: fs.append((b, f_))
        rec = dict(i=r.Index, td=r.td, raw=r.raw, ok=False)
        if not fs: res.append(rec); continue
        b, f_ = min(fs); z = pd.read_parquet(f_); z = z[z.right == 'C']
        z['ts'] = pd.to_datetime(z.timestamp.astype(str).str[:19])
        z = z[z.ts.dt.normalize() == r.td]
        o = z[(z.ts.dt.strftime('%H:%M') == '09:35') & (z.bid > 0) & (z.ask > z.bid)]
        cz = z[(z.ts.dt.strftime('%H:%M') == '15:50')].set_index('strike')
        if len(o) < 3 or cz.empty: res.append(rec); continue
        pz = pd.read_parquet(f_); pz = pz[pz.right == 'P']; pz['ts'] = pd.to_datetime(pz.timestamp.astype(str).str[:19])
        po = pz[(pz.ts == o.ts.iloc[0]) & (pz.bid > 0)].set_index('strike')
        oo = o.set_index('strike'); cm = ((oo.bid + oo.ask) / 2); pm = ((po.bid + po.ask) / 2)
        kk = cm.index.intersection(pm.index)
        if not len(kk): res.append(rec); continue
        k0 = (cm[kk] - pm[kk]).abs().idxmin(); S = k0 + cm[k0] - pm[k0]
        exp = pd.Timestamp(b); T = max((exp - r.td).days, .5) / 365
        oo = oo[oo.index < S]
        if oo.empty: res.append(rec); continue
        v, dl = civ(np.full(len(oo), S), oo.index.values, np.full(len(oo), T), ((oo.bid + oo.ask) / 2).values, np.zeros(len(oo)))
        j = np.abs(dl - .80).argmin(); K = oo.index[j]; q = oo.iloc[j]
        if K not in cz.index or cz.bid[K] <= 0: res.append(rec); continue
        rec.update(ok=True, dte=(exp - r.td).days, delta=dl[j], ba=(q.ask - q.bid) / ((q.ask + q.bid) / 2), prem=q.ask / S,
                   call=(cz.bid[K] - q.ask) / S, callmid=(((cz.bid[K] + cz.ask[K]) / 2) - (q.ask + q.bid) / 2) / S)
        res.append(rec)
    R = pd.DataFrame(res).set_index('i'); C5 = R[R.ok]
    print(f"    events {len(R)}; with a 09:35 and 15:50 quote: {len(C5)} (IS {(C5.td < '2024').sum()}, OOS {(C5.td >= '2024').sum()})")
    if len(C5):
        print(f"    call: dte median {C5.dte.median():.0f}, delta {C5.delta.median():.2f}, bid-ask at 09:35 median {C5.ba.median():.1%} of mid, "
              f"premium {C5.prem.median():.1%} of spot; per event call (ask->bid) {C5.call.mean():+.2%} (mid->mid {C5.callmid.mean():+.2%}) vs "
              f"shares raw {C5.raw.mean():+.2%} - 0.10% cost")
        for lim in (.02, .05, 1.):
            use = C5[C5.ba < lim]
            rr_ = E.raw - .001; aa = pd.Series(1., E.index)
            rr_[use.index] = use.call; aa[use.index] = use.prem
            nb = rr_.groupby(E.td).mean().reindex(ix).fillna(0); na = aa.groupby(E.td).mean().reindex(ix)
            na = na.where(A0['buyback'] > 0, 0).fillna(0)
            print(f"  bid-ask < {lim:.0%}: {len(use)} events by call (IS {(use.td < '2024').sum()}, OOS {(use.td >= '2024').sum()})")
            run(f"385 calls ba<{lim:.0%}, no capital freed", Om2={'buyback': O0['buyback'] + (nb - bb)})
            run(f"385 calls ba<{lim:.0%}, freed capital to stack", Om2={'buyback': O0['buyback'] + (nb - bb) + (A0['buyback'] - na) * bill},
                Am2={'buyback': na})

# ---------------------------------------------------------------- 387
if '387' in SEC:
    print("\n== 387 realism: no bills on cash released by an overlay sale, on its T+1 settlement day")
    dAw = A0.mul(w0).diff().fillna(0)
    net = (-dAw.sum(1)).clip(lower=0); gross = (-dAw).clip(lower=0).sum(1)
    for nm, z in (('net', net), ('gross per leg', gross)):
        e = EB - z.shift(1).fillna(0) * bill
        print(f"  {nm}: released cash mean {z.mean():.1%} of equity per day; lost bills {(z.shift(1).fillna(0) * bill).sum():.2%} over the sample")
        dsum(f"387 corrected baseline ({nm})", e)
