"""Global ideas 388-399 (engine/reports/new_ideas_2026-12-27.md, mix weights, gates and cross-leg interactions), 2026-12-27.
Frame: main strategy at the main weights w0 on the rerun live stack (dh.py; baseline EB 60.3 / 2.66 / -12.4). Overlay changes
free / use capital through the stack (idle-capital-to-stack), gross <= 100% checked.
  388 VIX/VIX3M > 1.05 x0.5 gate by leg: each active overlay alone, every pair, equity legs, BTC legs, all (= idea 41 gate)
  389 BTC legs exempt from the equity gate (equity legs gated); BTC legs x0.5 while BTC < its 50 / 100-day average
  390 shares-leg trades entered the session after a QQQ <= -4% close at half size
  391 buyback event and shares-leg trade in the same name within 5 sessions: 2x the buyback event / 2x the shares trade
  392 stack put delta 0.20 -> 0.15 while >= 15 shares-leg slots are open (prior day): SEC=392p writes the trigger file,
      n392_stack.py reruns the stack, SEC=392 swaps it in
  393 overlay weights scaled by return share / share of the 10 worst IS drawdowns (full and square-root damped)
  394 weights refit every two years (2022, 2024, 2026) on the past 3 years, frozen between; OOS only
  395 year-to-date drawdown brake on the shares leg (x2/3 while its own $1 is down > 8% YTD, until a new YTD high)
  396 BTC capitulation vs shares-leg capital clash (count days where gross would pass 100%)
  397 bull call 1.5x when <= 5 slots open, 0.5x when >= 15
  398 BTC legs x0.5 while UUP 63-day return > +2%
  399 main weights refit at IS Sharpe bars 3.0 / 3.05 / 3.2 (logged stack, as mix_sweep) and near the rerun bar
Usage: deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n388_399_mix.py"""
import os, itertools
exec(open('engine/experiments/ideas100d/dh.py').read())
SEC = os.environ.get('SEC', '388,389,390,391,392p,393,394,395,396,397,398,399').split(',')
ACT = [c for c in COLS if W[c] > .005]
EQ = [c for c in ACT if c not in BL]
print(f"\nactive overlays: " + ", ".join(f"{c} {W[c]:.0%}" for c in ACT))


def qe(gm=None, Om2=None, Am2=None, w=None):
    """quiet main-weights series with scaled / modified columns; returns (e, max use)."""
    Om, Am = scaled(gm or {}); Om.update(Om2 or {}); Am.update(Am2 or {})
    O_, A_ = O0.copy(), A0.copy()
    for c, v in Om.items(): O_[c] = v
    for c, v in Am.items(): A_[c] = v
    ww = w0 if w is None else w
    Ov_, Av_ = O_.to_numpy(float), A_.to_numpy(float)
    s = np.clip(1 - Av_ @ ww, 0, 1); e = Ov_ @ ww + s * np.asarray(G0, float) - np.abs(np.diff(s, prepend=s[0])) * 2e-4
    return pd.Series(e, ix), float((Av_ @ ww).max())


chk = (qe()[0] - EB).abs().max(); print(f"quiet evaluator vs EB: max abs diff {chk:.1e}")
E41, _ = qe({c: GV for c in ACT})
print(f"VIX/VIX3M > 1.05 gate days {int(VG.sum())} ({int(VG[IS].sum())} IS, {int(VG[~IS].sum())} OOS)")
dsum("41 all overlays gated (reference)", E41)


def ctrl(lbl, mk, n=20):
    """mk(rng) -> series; prints the 20-seed median deltas vs EB and how many seeds pass."""
    z = stats(EB); res = []; npass = 0
    for sd in range(n):
        a = stats(mk(np.random.default_rng(sd))); res.append(a)
        npass += all(a[k] > z[k] for k in ('ci', 'si', 'co', 'so', 'ct', 'st'))
    md = {k: np.median([r[k] for r in res]) for k in ('ci', 'si', 'co', 'so', 'ct', 'st')}
    print(f"  CONTROL {lbl:46s} 20-seed median IS {100 * (md['ci'] - z['ci']):+.1f} / {md['si'] - z['si']:+.2f} | OOS "
          f"{100 * (md['co'] - z['co']):+.1f} / {md['so'] - z['so']:+.2f} | ex-top10 {100 * (md['ct'] - z['ct']):+.1f} / "
          f"{md['st'] - z['st']:+.2f} | seeds passing {npass}/{n}")


# shares-leg trades (taken under the 20-slot cap)
TK = TT[k].copy(); TK['i'] = np.flatnonzero(k)
TK['d_in'] = pd.to_datetime(TK.d_in); TK['d_out'] = pd.to_datetime(TK.d_out)
TK = TK[TK.d_in >= ix[0]].sort_values('d_in')
print(f"shares-leg trades taken: {len(TK)} (IS {(TK.d_in < '2024').sum()}, OOS {(TK.d_in >= '2024').sum()})")


def shares_mod(rows, f):
    """size multiplier f on the given trade rows -> (O, A) of the shares column."""
    dO = np.zeros(len(ix)); dA = np.zeros(len(ix))
    for i in rows:
        p = M[i]; act = (p != 0).astype(float)
        dO += (f - 1) * (.5 * p - act / 20 * bill.to_numpy()); dA += (f - 1) * act / 20
    return O0['shares'] + dO, A0['shares'] + dA


# ---------------------------------------------------------------- 388
if '388' in SEC:
    print("\n== 388 VIX/VIX3M gate by leg (x0.5 at the prior close), freed capital to the stack")
    res = []
    for n in (1, 2):
        for s in itertools.combinations(ACT, n):
            e, mu = qe({c: GV for c in s}); a = stats(e); res.append((s, e))
            dsum(f"388 gate {' + '.join(s)}", e)
    for nm, s in (('equity legs', EQ), ('BTC legs', BL)):
        e, _ = qe({c: GV for c in s}); dsum(f"388 gate {nm}", e); dsum(f"388 gate {nm} vs all gated", e, E41)
    x = E41 - EB
    for y in sorted(set(ix.year)):
        print(f"      {y}: all-gated minus main {x[ix.year == y].sum():+.2%}", end='')
    print()

# ---------------------------------------------------------------- 389
if '389' in SEC:
    print("\n== 389 BTC legs exempt from the equity gate; BTC's own trend gate")
    EQG = {c: GV for c in EQ}
    e1, _ = qe(EQG); dsum("389 equity legs gated, BTC legs ungated", e1); dsum("389   same vs all gated (control = main gated)", e1, E41)
    cal = pd.date_range('2017-09-01', ix[-1], freq='D'); bc = btc.reindex(cal).ffill()
    to_us = lambda g: g.reindex(cal).ffill().shift(2).reindex(ix, method='ffill')
    for L in (50, 100):
        below = to_us(bc < bc.rolling(L).mean()).fillna(False).astype(bool)
        gb = pd.Series(np.where(below, .5, 1.), ix)
        actb = below & (sum(B['pos ' + c] for c in BL) > 0)
        print(f"  BTC < {L}-day average: {int(below.sum())} sessions, BTC legs active then {int(actb.sum())} ({int(actb[~IS].sum())} OOS), "
              f"flips {int(below.astype(int).diff().abs().sum())}")
        e2, _ = qe({c: gb for c in BL}); dsum(f"389 BTC legs x0.5 below {L}d, no equity gate", e2)
        e3, _ = qe(EQG | {c: gb for c in BL}); dsum(f"389 equity gated + BTC x0.5 below {L}d", e3)
        dsum(f"389   same vs all gated", e3, E41)
        e4, _ = qe({c: (GV * gb) for c in BL} | EQG); dsum(f"389 all gated + BTC x0.5 below {L}d (stacked)", e4, E41)

# ---------------------------------------------------------------- 390
if '390' in SEC:
    print("\n== 390 shares-leg trades entered the session after a QQQ <= -4% close at half size")
    qr = r_('QQQ'); cd = ix[(qr <= -.04).to_numpy()]
    nd = set(ix[np.minimum(ix.searchsorted(cd) + 1, len(ix) - 1)])
    print(f"  QQQ <= -4% closes: {len(cd)} ({', '.join(f'{d:%Y-%m-%d}' for d in cd)})")
    for nm, days in (('session after', nd), ('crash day or session after', nd | set(cd))):
        sel = TK[TK.d_in.isin(days)]
        print(f"  trades entered {nm}: {len(sel)} (IS {(sel.d_in < '2024').sum()}, OOS {(sel.d_in >= '2024').sum()}), on {sel.d_in.nunique()} days; "
              f"per trade mean {sel.r.mean():+.2%} median {sel.r.median():+.2%} vs all {TK.r.mean():+.2%} / {TK.r.median():+.2%}")
        if sel.d_in.nunique() < 1:
            continue
        o, a = shares_mod(sel.i, .5); e, _ = qe(Om2={'shares': o}, Am2={'shares': a})
        dsum(f"390 x0.5 {nm}", e)
        if nm == 'session after':
            pool = TK.i.to_numpy()
            def _rc(g):
                o_, a_ = shares_mod(g.choice(pool, len(sel), replace=False), .5)
                return qe(Om2={'shares': o_}, Am2={'shares': a_})[0]
            ctrl("390 random trades x0.5 (same count)", _rc)

# ---------------------------------------------------------------- 391
if '391' in SEC:
    print("\n== 391 buyback event and shares-leg trade in the same name within 5 sessions")
    EV = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
    EV = EV[(EV.sz >= .05) & (EV.mcap >= 1e9)].dropna(subset=['oc']).reset_index(drop=True)
    from engine import data as _data
    spy = _data.bars('SPY'); spy.index = pd.to_datetime(spy.index).normalize()
    EV['td'] = ix[np.minimum(ix.searchsorted(EV.filed) + 1, len(ix) - 1)]
    EV = EV[EV.filed >= ix[0] - pd.Timedelta(days=5)].reset_index(drop=True)
    EV['x'] = EV.oc + (spy.close / spy.open - 1).reindex(EV.td).values - .001 - bill.reindex(EV.td).values
    chk = (EV.groupby('td').x.mean().reindex(ix).fillna(0) - O0['buyback']).abs().max(); print(f"  buyback rebuild max abs diff {chk:.1e}")
    pos = {d: j for j, d in enumerate(ix)}
    ov_e, ov_t = [], []
    for j, r in EV.iterrows():
        z = TK[TK.t.astype(str).str.replace('-', '.') == str(r.ticker).replace('-', '.')]
        z = z[(z.d_in.map(pos) - pos[r.td]).abs() <= 5]
        if len(z): ov_e.append(j); ov_t += list(z.i)
    ov_t = sorted(set(ov_t))
    nrm = lambda s: s.astype(str).str.replace('-', '.').str.upper()
    shared = set(nrm(EV.ticker)) & set(nrm(TK.t))
    print(f"  diagnostic: {EV.ticker.nunique()} buyback names, {TK.t.nunique()} shares-leg names, {len(shared)} in both "
          f"({', '.join(sorted(shared)[:20])})")
    for wd in (20, 60):
        n_ = 0
        for j, r in EV.iterrows():
            z = TK[nrm(TK.t) == str(r.ticker).replace('-', '.').upper()]
            n_ += int(((z.d_in.map(pos) - pos[r.td]).abs() <= wd).any())
        print(f"  overlaps within {wd} sessions: {n_} events")
    print(f"  overlaps: {len(ov_e)} buyback events, {len(ov_t)} shares trades (rule needs >= 30)")
    if len(ov_e):
        print(f"  overlapping events: excess per event mean {EV.x[ov_e].mean():+.2%} median {EV.x[ov_e].median():+.2%} vs all {EV.x.mean():+.2%}")
        print(EV.loc[ov_e, ['ticker', 'filed', 'td', 'x']].to_string())
    if len(ov_t):
        tr = TK[TK.i.isin(ov_t)]
        print(f"  overlapping trades: per trade mean {tr.r.mean():+.2%} median {tr.r.median():+.2%} vs all {TK.r.mean():+.2%}")
    if len(ov_e):
        m = np.ones(len(EV)); m[ov_e] = 2.
        d = EV.assign(m=m).groupby('td')
        ob = O0['buyback'] + d.apply(lambda g: ((g.m - 1) * g.x).sum() / len(g)).reindex(ix).fillna(0)
        ab = A0['buyback'] * d.m.mean().reindex(ix).fillna(1.)
        e, mu = qe(Om2={'buyback': ob}, Am2={'buyback': ab}); dsum("391 2x buyback event on overlap", e); print(f"    max use {mu:.0%}")
    if len(ov_t):
        o, a = shares_mod(ov_t, 2.); e, mu = qe(Om2={'shares': o}, Am2={'shares': a}); dsum("391 2x shares trade on overlap", e)
        print(f"    max use {mu:.0%}")

# ---------------------------------------------------------------- 392
if '392p' in SEC:
    print("\n== 392 prep: shares-leg slots open at the prior close")
    no = nopen.reindex(ix).fillna(0)
    sv = pd.Series(np.where(no >= 15, .9, .6), ix, name='share')         # stack_var VAR=share: > .80 -> put delta .15, else .20
    sv.to_csv('engine/.cache/studies/n392_swingbook.csv')
    fr = ix[ix.weekday == 4]
    print(f"  sessions with >= 15 open: {int((no >= 15).sum())} ({int((no >= 15)[IS].sum())} IS); Fridays {int((no.reindex(fr) >= 15).sum())}; "
          f">= 10 open {int((no >= 10).sum())}; max open {int(no.max())}")
if '392' in SEC:
    print("\n== 392 stack put delta 0.20 -> 0.15 while >= 15 shares-leg slots are open (prior day)")
    G1 = swap_stack('n100c_stack_share_d392.csv'); x = G1 - G0
    print(f"  stack stream changed on {int((x.abs() > 1e-9).sum())} days; stack alone diff sum {x.sum():+.2%}")
    O_, A_ = O0.to_numpy(float), A0.to_numpy(float); s = np.clip(1 - A_ @ w0, 0, 1)
    e = pd.Series(O_ @ w0 + s * G1.to_numpy() - np.abs(np.diff(s, prepend=s[0])) * 2e-4, ix)
    dsum("392 put delta 0.15 while >= 15 slots open", e)

# ---------------------------------------------------------------- 393
if '393' in SEC:
    print("\n== 393 overlay weights by IS drawdown contribution")
    eps = dd_eps(EB[IS].reindex(ix).fillna(0).where(IS, 0), 10)
    dd_days = pd.Series(False, ix)
    for pk, t, c in eps:
        dd_days |= (ix > pk) & (ix <= t)
    s0 = np.clip(1 - A0.to_numpy(float) @ w0, 0, 1)
    rows = []
    for c in ACT:
        j = COLS.index(c)
        contrib = W[c] * (O0[c] - A0[c] * G0)                            # leg's excess return net of the stack it displaces
        rows.append((c, contrib[IS].sum(), contrib[dd_days].sum()))
    R = pd.DataFrame(rows, columns=['leg', 'ret', 'dd']).set_index('leg')
    R['ret share'] = R.ret / R.ret.sum(); R['dd share'] = R.dd / R.dd.sum()
    R['ratio'] = np.where(R.dd < 0, (R['ret share'] / R['dd share']).clip(.25, 2.), 2.)
    print(f"  10 worst IS drawdowns: {', '.join(f'{c:+.1%}' for _, _, c in eps)} ({int(dd_days.sum())} days)")
    print(R.round(3).to_string())
    for nm, pw in (('full', 1.), ('square-root damped', .5)):
        w = w0.copy()
        for c in ACT:
            w[COLS.index(c)] *= R.ratio[c] ** pw
        mu = (A0.to_numpy(float)[IS] @ w).max(); mu0 = (A0.to_numpy(float)[IS] @ w0).max()
        if mu > mu0: w = w * mu0 / mu
        e, mx = qe(w=w)
        print(f"  {nm}: " + ", ".join(f"{c} {w[COLS.index(c)]:.0%}" for c in ACT) + f"; max use {mx:.0%}")
        dsum(f"393 {nm}", e)

# ---------------------------------------------------------------- 394
if '394' in SEC:
    print("\n== 394 weights refit every two years on the past 3 years (2022, 2024, 2026), frozen between; OOS decides")
    IS_keep = IS.copy(); setG(G0); O, A = O0.copy(), A0.copy(); Ov, Av = O.to_numpy(), A.to_numpy()
    eR = pd.Series(np.nan, ix); WS = {}
    for y0 in (2022, 2024, 2026):
        win = (ix >= f'{y0 - 3}-01-01') & (ix < f'{y0}-01-01')
        app = (ix >= f'{y0}-01-01') & (ix < f'{y0 + 2}-01-01')
        if not app.any(): continue
        IS = win
        for bar_nm, ob in (('IS Sharpe >= 3.1 bar', lambda e: ocg(e) if osh(e) * 252 ** .5 >= 3.1 else -1e9),):
            ws = best_of(osh); w = best_of(ob, [ws, w0])
            if ob(ev(w, m=IS)) < -1e8: w = ws; bar_nm += ' (infeasible: max Sharpe)'
        sh_w = osh(ev(w, m=IS)) * 252 ** .5
        WS[y0] = w; eR[app] = ev(w)[app]
        print(f"  fit {y0 - 3}-{y0 - 1} ({bar_nm}, window Sharpe {sh_w:.2f}) -> {y0}-{y0 + 1}: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(COLS, w) if v > .005))
    IS = IS_keep
    eR = eR.fillna(EB)
    for nm, m in (('2022-23', (ix >= '2022') & (ix < '2024')), ('OOS 2024+', ~IS)):
        a, z = eR[m], EB[m]
        print(f"  {nm}: refit {cagr(a + bill[m]):.1%} / {sh(a):.2f} vs fixed w0 {cagr(z + bill[m]):.1%} / {sh(z):.2f}; "
              f"without own 10 best days {cagr(a.drop(a.nlargest(10).index) + bill[m].drop(a.nlargest(10).index)):.1%} vs "
              f"{cagr(z.drop(z.nlargest(10).index) + bill[m].drop(z.nlargest(10).index)):.1%}")
    dsum("394 refit every 2 years (2020-21 = w0)", eR)

# ---------------------------------------------------------------- 395
if '395' in SEC:
    print("\n== 395 year-to-date drawdown brake on the shares leg (x2/3, own $1 down > X% YTD, until a new YTD high)")
    q = (1 + O0['shares'] + bill).cumprod()
    print(f"  shares slice in use: mean {A0['shares'].mean():.0%} (8% of deployed capital ~ {.08 * A0['shares'].mean():.1%} of the slice)")
    for th in (.02, .03, .05, .08, .12):
        on = False; g = []; yr = None; y0 = hi = None; prev = None
        for d, v in q.items():
            if d.year != yr:
                yr = d.year; y0 = hi = (prev if prev is not None else v); on = False
            g.append(2 / 3 if on else 1.)                                 # decided at the prior close
            hi = max(hi, v)
            if not on and v / y0 - 1 < -th: on = True
            elif on and v >= hi and v > y0: on = False
            prev = v
        g = pd.Series(g, ix)
        sw = int((g.diff().abs() > 0).sum())
        print(f"  {th:.0%}: brake on {int((g < 1).sum())} sessions ({int((g < 1)[~IS].sum())} OOS), {sw // 2 + sw % 2} episodes, "
              f"years {sorted(set(ix[g < 1].year))}")
        e, _ = qe({'shares': g}); dsum(f"395 brake {th:.0%}", e)
        if (g < 1).sum() > 0 and th <= .03:
            nb = int((g < 1).sum())
            ctrl("395 random brake windows (same length)", lambda r: qe({'shares': pd.Series(np.roll(g.to_numpy(), int(r.integers(60, len(ix) - 60))), ix)})[0])

# ---------------------------------------------------------------- 396
if '396' in SEC:
    print("\n== 396 BTC capitulation vs shares-leg capital clash")
    u = pd.Series(A0.to_numpy(float) @ w0, ix); cap = B['pos btc capitulation'] > 0; sh_ = nopen > 0
    print(f"  overlay use max {u.max():.0%}; days > 100% {int((u > 1).sum())}; > 95% {int((u > .95).sum())}; capitulation active {int(cap.sum())}, "
          f"with shares open {int((cap & sh_).sum())}, and use > 90% {int((cap & sh_ & (u > .9)).sum())}")
    print("  -> the idle-capital-to-stack frame never needs > 100%: the rule changes nothing (no-op)")

# ---------------------------------------------------------------- 397
if '397' in SEC:
    print("\n== 397 bull call follows the shares-leg count (1.5x when <= 5 open, 0.5x when >= 15, prior close)")
    no = nopen.reindex(ix).fillna(0).shift(1).fillna(0)
    for lo, hi_, glo, ghi in ((5, 15, 1.5, .5), (5, 15, 1.5, 1.), (5, 15, 1., .5), (3, 12, 1.5, .5)):
        g = pd.Series(np.where(no <= lo, glo, np.where(no >= hi_, ghi, 1.)), ix)
        e, mu = qe({'bull call': g})
        print(f"  <= {lo}: {int((no <= lo).sum())} days, >= {hi_}: {int((no >= hi_).sum())} days; max use {mu:.0%}")
        dsum(f"397 bull call x{glo} (<= {lo}) / x{ghi} (>= {hi_})", e)
    bc_ = O0['bull call']
    for nm, m in (('<= 5 open', no <= 5), ('6-14', (no > 5) & (no < 15)), ('>= 15', no >= 15)):
        print(f"    bull call per $1 when {nm}: mean {bc_[m].mean() * 1e4:+.1f} bp/day, Sharpe {sh(bc_[m]):.2f}, days {int(m.sum())}")

# ---------------------------------------------------------------- 398
if '398' in SEC:
    print("\n== 398 BTC legs x0.5 while UUP 63-day return > +2% (prior close)")
    uup = P.px('UUP')
    up = pv(uup.pct_change(63) > .02).astype(bool)
    gb = pd.Series(np.where(up, .5, 1.), ix); actb = up & (sum(B['pos ' + c] for c in BL) > 0)
    print(f"  UUP on disk {uup.index.min():%Y-%m-%d}..{uup.index.max():%Y-%m-%d}; gate on {int(up.sum())} sessions, BTC legs active then "
          f"{int(actb.sum())} ({int(actb[~IS].sum())} OOS), episodes {int((up.astype(int).diff() == 1).sum())}")
    for th in (.01, .02, .03):
        upt = pv(uup.pct_change(63) > th).astype(bool); gt = pd.Series(np.where(upt, .5, 1.), ix)
        e, _ = qe({c: gt for c in BL}); dsum(f"398 BTC x0.5 when UUP 63d > {th:.0%}", e)
        e2, _ = qe({c: gt * GV for c in BL} | {c: GV for c in EQ}); dsum(f"398 same on top of the all-gated main", e2, E41)

# ---------------------------------------------------------------- 399
if '399' in SEC:
    print("\n== 399 main weights at other IS Sharpe bars")
    O, A = O0.copy(), A0.copy(); Ov, Av = O.to_numpy(), A.to_numpy()
    for stk, G_ in (('logged stack (as mix_sweep)', GLOG), ('rerun stack', G0)):
        setG(G_); ws = best_of(osh)
        bars = (3.0, 3.05, 3.1, 3.15, 3.2) if stk.startswith('logged') else (round(SHIS - .1, 3), round(SHIS - .05, 3), round(SHIS, 3), round(SHIS + .05, 3))
        for t in bars:
            setG(G_); w = best_of(lambda e, t=t: ocg(e) if osh(e) * 252 ** .5 >= t else -1e9, [ws, w0])
            setG(G0); e, mu = qe(w=w)
            print(f"  {stk} bar {t}: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(COLS, w) if v > .005) + f"; max use {mu:.0%}")
            dsum(f"399 {stk.split(' ')[0]} bar {t}", e)
    setG(G0)
