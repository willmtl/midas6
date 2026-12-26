"""Harness for the four margin-only leads (margin_leads*.py, 2026-12-26). exec() this file (not import).
Builds on bh.py (rerun live stack, main-strategy streams O0 / A0, columns: shares, buyback, noise long, bull call, rsi2,
cef cheap, btc sleeve gated, btc sleeve, btc capitulation).

Baselines (both no margin, overlays cut pro rata on any day they want more than equity, the stack holds the rest):
  MAIN   live weights (engine/live/plan_live.py WEIGHTS[1.0], goal_round6): shares 86%, buyback 24%, bull call 4%,
         BTC sleeve gated 20%, BTC sleeve 20%, capitulation 44%; every overlay x0.5 on days after a close with VIX/VIX3M > 1.05.
  W0     the brief's numbers (60.3 / 2.66): bh.py main weights w0 (72/22/4/12/18/40), no VIX gate.

mixe(base, leg=(r, a), x, fund, cap) -> (daily excess series, info). The new leg takes L = x * a of equity per day
(a = 0..1 activity known the day before, r = its excess return over bills per $1). Funding:
  stack    from the stack's slice (the stack holds 1 - overlays - L); with cap=False, a day where overlays + L > 1 cuts all
           of them pro rata (as rejudge.py); with cap=True the leg only gets the headroom min(L, 1 - overlays).
  idle     only from capital the stack itself holds in T-bills: on days the 5-day QQQ vol guard halves the stack
           (bh.py _gg = 0.5), idle = stack slice x (1 - gg) x (1 - 0.3 swing slots); L <= idle; nothing else changes.
  btc      from the three BTC legs (scaled down pro rata, L <= their use that day).
  overlays from every overlay pro rata (L <= their use).
  tbill    a permanent reserve of x in T-bills (taken from the stack every day); the leg uses it when active.
  margin   on top of equity: gross 1 + L, borrowed at bills + 1% a year (reference only).
ctl=True gives the matching control: the same funding cut with the leg's money held in T-bills (r = 0).
Costs: stack size change 2 bp (mix_sweep); leg activity changes cost c_leg per unit (given with the leg)."""
exec(open('engine/experiments/ideas100c/bh.py').read())
COLS = list(O0.columns); BL = ['btc sleeve gated', 'btc sleeve', 'btc capitulation']; BLi = [COLS.index(k) for k in BL]
Ov0, Av0 = O0.to_numpy(), A0.to_numpy(); bv = bill.to_numpy(); Gv0 = G0.to_numpy()
WLIVE = np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44])
_rt = (P.fred('VIXCLS') / P.fred('VXVCLS')).dropna()
VG = pv(_rt > 1.05).astype(bool).to_numpy()
MULT = np.where(VG, .5, 1.)
IDLEF = ((1 - _gg) * (1 - .3 * _Ns)).to_numpy()                      # share of the stack slice sitting in bills (vol guard)
BASES = {'MAIN': (WLIVE, MULT), 'W0': (w0, np.ones(len(ix)))}
r_ = lambda t: P.px(t).pct_change().reindex(ix).fillna(0)


def mixe(base='MAIN', leg=None, x=0., fund='stack', cap=False, ctl=False, c_leg=1e-3, cost=2e-4, spread=.01, bmult=None, Ovx=None):
    """returns (e, info). leg = (r excess per $1, a activity 0..1) as arrays/Series on ix. bmult: optional per-column
    daily multiplier on the base weights (T x K) applied before funding (e.g. tightened BTC legs). Ovx: replacement
    T x K excess-return matrix for the overlays (e.g. BTC legs holding ETH instead)."""
    w, m = BASES[base]
    Wt = w[None, :] * m[:, None] * (1 if bmult is None else bmult)
    OV = Ov0 if Ovx is None else Ovx
    ou = Av0 * Wt; orr = OV * Wt
    if leg is None:
        r = np.zeros(len(ix)); a = np.zeros(len(ix))
    else:
        r, a = (np.asarray(pd.Series(v, ix).reindex(ix).fillna(0) if isinstance(v, pd.Series) else v, float) for v in leg)
    if ctl:
        r = np.zeros(len(ix))
    u = ou.sum(1); L = x * a; G = Gv0.copy(); extra = np.zeros(len(ix))
    if fund == 'stack':
        if cap:
            L = np.minimum(L, np.clip(1 - u, 0, None))
        tot = u + L; k = np.minimum(1, 1 / np.maximum(tot, 1e-9)); s = np.clip(1 - tot, 0, 1)
        e = k * (orr.sum(1) + L * r) + s * G - np.abs(np.diff(s, prepend=s[0])) * cost
        peak = tot
    elif fund in ('idle', 'margin'):
        k = np.minimum(1, 1 / np.maximum(u, 1e-9)); s = np.clip(1 - u, 0, 1)
        if fund == 'idle':
            L = np.minimum(L, s * IDLEF); peak = u + s
        else:
            extra = -L * spread / 252; peak = np.maximum(u, 1) + L
        e = k * orr.sum(1) + s * G - np.abs(np.diff(s, prepend=s[0])) * cost + L * r + extra
    elif fund in ('btc', 'overlays') or fund.startswith('col:'):
        idx = BLi if fund == 'btc' else [COLS.index(fund[4:])] if fund.startswith('col:') else list(range(len(COLS)))
        src = ou[:, idx].sum(1); L = np.minimum(L, src)
        g = np.where(src > 0, 1 - L / np.where(src > 0, src, 1), 1.)
        Wt2 = Wt.copy(); Wt2[:, idx] = Wt[:, idx] * g[:, None]
        ou2 = Av0 * Wt2; orr2 = OV * Wt2
        c_cut = np.abs(np.diff(g, prepend=1.)) * src * (3e-3 if fund == 'btc' else 1e-3)
        tot = ou2.sum(1) + L; k = np.minimum(1, 1 / np.maximum(tot, 1e-9)); s = np.clip(1 - tot, 0, 1)
        e = k * (orr2.sum(1) + L * r) + s * G - np.abs(np.diff(s, prepend=s[0])) * cost - c_cut
        peak = tot
    elif fund == 'tbill':
        res = np.full(len(ix), x); L = np.minimum(L, res)
        tot = u + res; k = np.minimum(1, 1 / np.maximum(tot, 1e-9)); s = np.clip(1 - tot, 0, 1)
        e = k * (orr.sum(1) + L * r) + s * G - np.abs(np.diff(s, prepend=s[0])) * cost
        peak = tot
    e = e - np.abs(np.diff(L, prepend=0.)) * (0 if ctl else c_leg)
    return pd.Series(e, ix), dict(L=pd.Series(L, ix), peak=float(np.max(peak)), peak_post=float(np.max(np.minimum(peak, 1) if fund != 'margin' else peak)),
                                  cut=int((peak > 1 + 1e-9).sum()) if fund != 'margin' else 0)


def S(e):
    return stats(e)


def episodes(L):
    on = (np.asarray(L) > 1e-6).astype(int)
    st_ = np.flatnonzero(np.diff(np.r_[0, on]) == 1); en = np.flatnonzero(np.diff(np.r_[on, 0]) == -1)
    return list(zip(st_, en))


def worst_month(e):
    x = (1 + e + bill).groupby(ix.to_period('M')).prod() - 1
    return float(x.min()), str(x.idxmin())


def rob(lbl, e, b, info, show_years=True, trades=None):
    """full / IS / OOS / ex-top10 vs baseline b, lead's 10 best difference days removed, by year, episodes, gross, DD, worst month"""
    a, z = S(e), S(b); d = e - b
    top = d.nlargest(10).index; et = e.copy(); et[top] = b[top]; t = S(et)
    eps = episodes(info['L']); eg = [float(d.iloc[i:j + 1].sum()) for i, j in eps]
    ok = {'IS': a['ci'] > z['ci'] and a['si'] > z['si'], 'OOS': a['co'] > z['co'] and a['so'] > z['so'],
          'ex-top10': a['ct'] > z['ct'] and a['st'] > z['st'], 'lead-top10-out': t['c'] > z['c'] and t['s'] > z['s']}
    wm = worst_month(e)
    print(f"{lbl:58s} {a['c']:6.1%} {a['s']:4.2f} {a['dd']:6.1%} | IS {a['ci']:6.1%} {a['si']:4.2f} | OOS {a['co']:6.1%} {a['so']:4.2f} | "
          f"ex10 {a['ct']:6.1%} {a['st']:4.2f} | lead10out {t['c']:6.1%} {t['s']:4.2f} | peak {info['peak']:.0%} cut {info['cut']}d | "
          f"ep {len(eps)}{'' if trades is None else f' tr {trades}'} | wm {wm[0]:+.1%} {wm[1]} | "
          f"{'PASS' if all(ok.values()) else 'fail ' + ','.join(k for k, v in ok.items() if not v)}")
    if show_years:
        print(f"    diff by year: " + " ".join(f"{y} {d[ix.year == y].sum():+.1%}" for y in sorted(set(ix.year)))
              + f" | episodes positive {sum(g > 0 for g in eg)}/{len(eg)}, best episode {max(eg) / sum(eg) if eg and sum(eg) > 0 else float('nan'):.0%} of the gain")
    return dict(a=a, z=z, t=t, ok=all(ok.values()), okd=ok, eps=len(eps), peak=info['peak'], wm=wm, eg=eg)


def basehdr():
    for nm in BASES:
        e, i = mixe(nm); a = S(e)
        print(f"BASE {nm:6s} {a['c']:6.1%} {a['s']:4.2f} {a['dd']:6.1%} | IS {a['ci']:6.1%} {a['si']:4.2f} | OOS {a['co']:6.1%} {a['so']:4.2f} | "
              f"ex10 {a['ct']:6.1%} {a['st']:4.2f} | peak use {i['peak']:.0%} cut {i['cut']}d | worst month {worst_month(e)[0]:+.1%}")
    print(f"VIX/VIX3M gate on {VG.mean():.1%} of days; stack vol guard (idle capital) on {(IDLEF > 0).mean():.1%} of days, "
          f"idle share of the stack slice when on: median {np.median(IDLEF[IDLEF > 0]):.0%}")


EB_ = {nm: mixe(nm)[0] for nm in BASES}
CUT_ = {nm: mixe(nm)[1]['cut'] for nm in BASES}
# no margin = gross <= 100% every day after the live pro-rata cut, and the leg adds no cut day beyond the base's own
# (MAIN itself wants up to 114% on 4 days and is cut pro rata; W0 never exceeds 98%)
nomargin = lambda info, base='MAIN': info['cut'] <= CUT_[base] and info['peak_post'] <= 1 + 1e-9
SHIS_ = {nm: S(EB_[nm])['si'] for nm in BASES}
ISC = lambda e: np.log1p((e + bill)[IS]).sum()


def ispick(cands, base='MAIN'):
    """cands: list of (label, e, info). IS pick: max IS log growth with IS Sharpe >= the base's and peak gross <= 1."""
    ok = [c for c in cands if S(c[1])['si'] >= SHIS_[base] - 1e-9 and nomargin(c[2], base)]
    best = max(ok, key=lambda c: ISC(c[1]), default=None)
    if best is None or ISC(best[1]) <= ISC(EB_[base]) + 1e-9:
        return None
    return best


SIZES = (.02, .05, .08, .12, .15)
FUNDS = (('stack', False), ('stack', True), ('idle', False), ('btc', False), ('overlays', False), ('tbill', False))
FN = lambda f, c: f + (' capped' if c else '')


def dline(lbl, e, info, base='MAIN'):
    a, z = S(e), S(EB_[base]); d = e - EB_[base]; top = d.nlargest(10).index; et = e.copy(); et[top] = EB_[base][top]; t = S(et)
    ok = (a['ci'] > z['ci'] and a['si'] > z['si'], a['co'] > z['co'] and a['so'] > z['so'], a['ct'] > z['ct'] and a['st'] > z['st'],
          t['c'] > z['c'] and t['s'] > z['s'])
    print(f"  {lbl:44s} full {100 * (a['c'] - z['c']):+5.1f} {a['s'] - z['s']:+.2f} | IS {100 * (a['ci'] - z['ci']):+5.1f} {a['si'] - z['si']:+.2f} | "
          f"OOS {100 * (a['co'] - z['co']):+5.1f} {a['so'] - z['so']:+.2f} | ex10 {100 * (a['ct'] - z['ct']):+5.1f} {a['st'] - z['st']:+.2f} | "
          f"lead10out {100 * (t['c'] - z['c']):+5.1f} {t['s'] - z['s']:+.2f} | DD {a['dd']:6.1%} | peak {info['peak']:4.0%} cut {info['cut']:3d}d | "
          f"{'IS' if ok[0] else '--'} {'OOS' if ok[1] else '---'} {'x10' if ok[2] else '---'} {'L10' if ok[3] else '---'}")
    return all(ok)


def grid(name, leg, c_leg=1e-3, sizes=SIZES, funds=FUNDS, ctl=True, base='MAIN', **kw):
    """every funding x size (deltas vs the base); controls = same cut, the leg's money in T-bills. Returns candidates."""
    print(f"\n--- {name}: grid vs {base} (deltas: CAGR points / Sharpe) ---")
    out = []
    for f_, c_ in funds:
        for x in sizes:
            e, i = mixe(base, leg, x, f_, c_, c_leg=c_leg, **kw)
            dline(f"{FN(f_, c_)} {x:.0%}", e, i, base); out.append((f"{name} | {FN(f_, c_)} {x:.0%}", e, i, dict(leg=leg, x=x, fund=f_, cap=c_, c_leg=c_leg, **kw)))
            if ctl and f_ not in ('idle',) and x in (sizes[1], sizes[-1]):
                ec, ic = mixe(base, leg, x, f_, c_, ctl=True, **kw); dline(f"   control (same cut, T-bills) {x:.0%}", ec, ic, base)
    return out


def margin_ref(name, leg, c_leg=1e-3, xs=(.05, .10, .20, .25), base='MAIN', **kw):
    print(f"\n--- {name}: MARGIN reference (leg on top of a fully invested main, borrowed at bills + 1%) ---")
    z = S(EB_[base])
    for x in xs:
        e, i = mixe(base, leg, x, 'margin', c_leg=c_leg, **kw); a = S(e)
        dline(f"margin {x:.0%}", e, i, base)
        print(f"      per 10% of margin: full CAGR {100 * (a['c'] - z['c']) / x * .1:+.2f} Sharpe {(a['s'] - z['s']) / x * .1:+.3f}; "
              f"IS {100 * (a['ci'] - z['ci']) / x * .1:+.2f}/{(a['si'] - z['si']) / x * .1:+.3f}, OOS {100 * (a['co'] - z['co']) / x * .1:+.2f}/"
              f"{(a['so'] - z['so']) / x * .1:+.3f}; max DD {a['dd']:.1%} (main {z['dd']:.1%}), worst month {worst_month(e)[0]:+.1%} "
              f"(main {worst_month(EB_[base])[0]:+.1%}), peak gross {i['peak']:.0%}")


def final(name, best, base='MAIN', trades=None, boot=True):
    print(f"\n=== {name}: IS-picked no-margin variant: {best[0] if best else 'none (no variant raises IS CAGR at IS Sharpe >= main)'}")
    if not best:
        return None
    r = rob(f"{best[0]} vs {base}", best[1], EB_[base], best[2], trades=trades)
    if base == 'MAIN' and len(best) > 3:                               # same rule rebuilt on the brief's W0 mix, judged vs W0
        e2, i2 = mixe('W0', **best[3])
        rob(f"same rule on W0 vs W0 (brief baseline)", e2, EB_['W0'], i2, show_years=False, trades=trades)
    if boot:
        print(f"    bootstrap (stationary blocks, mean 20 days, 1000 paths): better CAGR and Sharpe on {bootstrap(best[1], EB_[base]):.0%}")
    return r


def passes(cands, base='MAIN'):
    """every no-margin candidate passing IS, OOS, ex-top10 and lead-top10-out; then the maximin variant (best worst-case
    of IS / OOS / ex-top10 CAGR delta) with its full robustness line"""
    print(f"\n--- every no-margin variant passing IS, OOS, ex-top10 and lead-top10-out vs {base} ---")
    zb = S(EB_[base]); n = 0; sc = []
    for c in cands:
        if not nomargin(c[2], base): continue
        a = S(c[1]); d = c[1] - EB_[base]; top = d.nlargest(10).index; et = c[1].copy(); et[top] = EB_[base][top]; t = S(et)
        if all(a[k] > zb[k] for k in ('ci', 'si', 'co', 'so', 'ct', 'st')) and t['c'] > zb['c'] and t['s'] > zb['s']:
            n += 1; dline(c[0], c[1], c[2], base)
        sc.append((min(a['ci'] - zb['ci'], a['co'] - zb['co'], a['ct'] - zb['ct'], t['c'] - zb['c']), c))
    print(f"  {n} of {len(cands)} pass")
    if sc:
        m = max(sc, key=lambda z: z[0])[1]
        print(f"  maximin no-margin variant (largest worst-case CAGR delta over IS / OOS / ex-top10 / lead-top10-out): {m[0]}")
        rob(f"{m[0]} vs {base}", m[1], EB_[base], m[2], trades=len(episodes(m[2]['L'])))
        return m
    return None


def colfund(name, leg, c_leg, sizes=(.05, .10, .15), base='MAIN', **kw):
    """fund the leg from one overlay at a time (pro rata cut of that overlay only): which existing leg could it replace?"""
    print(f"\n--- {name}: funded from a single existing leg ---")
    out = []
    for k in COLS:
        if BASES[base][0][COLS.index(k)] == 0: continue
        for x in sizes:
            e, i = mixe(base, leg, x, 'col:' + k, c_leg=c_leg, **kw); dline(f"from {k} {x:.0%}", e, i, base)
            out.append((f"{name} | from {k} {x:.0%}", e, i, dict(leg=leg, x=x, fund='col:' + k, c_leg=c_leg, **kw)))
    return out


def legalone(lbl, r, a):
    """the leg's own per-$1 excess over bills on its active days (edge size), IS / OOS, episodes"""
    r, a = pd.Series(r, ix).fillna(0), pd.Series(a, ix).fillna(0); on = a > 0; x = (r * a)[on]
    def q(m):
        z = x[m[on.to_numpy()]] if len(x) else x
        return (f"n {len(z):4d} mean {z.mean() * 1e4:+6.1f} bp/day med {z.median() * 1e4:+6.1f} ann {z.mean() * 252:+6.1%} "
                f"Sharpe {z.mean() / z.std() * 252 ** .5 if len(z) > 5 and z.std() > 0 else float('nan'):5.2f}")
    eps = episodes(a.to_numpy())
    print(f"  leg alone {lbl:34s} active {on.mean():4.0%}, {len(eps):3d} episodes | IS {q(IS)} | OOS {q(~IS)}")
    gs = pd.Series(Gv0, ix)[on]; isn = np.asarray(IS)[on.to_numpy()]
    hur = lambda m: (x[m].mean() - gs[m].mean()) * 1e4 if m.sum() else float('nan')
    print(f"      the stack it displaces, same days: IS {gs[isn].mean() * 1e4:+6.1f} bp/day, OOS {gs[~isn].mean() * 1e4:+6.1f} bp/day "
          f"-> leg minus stack IS {hur(isn):+6.1f}, OOS {hur(~isn):+6.1f} bp/day (needs > 0 when funded from the stack)")


def bootstrap(e, b, n=1000, L_=20, seed=0):
    rng = np.random.default_rng(seed); N = len(ix); ev_, bv_ = e.to_numpy(), b.to_numpy(); bb = bv
    cg = lambda z, i: np.prod(1 + z[i] + bb[i]) ** (252 / N) - 1
    sh_ = lambda z, i: z[i].mean() / z[i].std()
    w = 0
    for _ in range(n):
        i = np.empty(N, int); i[0] = rng.integers(N)
        jump = rng.random(N) < 1 / L_; rnd = rng.integers(N, size=N)
        for t in range(1, N): i[t] = rnd[t] if jump[t] else (i[t - 1] + 1) % N
        w += (cg(ev_, i) > cg(bv_, i)) and (sh_(ev_, i) > sh_(bv_, i))
    return w / n
