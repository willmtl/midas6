"""Global ideas 415-425 (engine/reports/new_ideas_2026-12-27.md, robustness of the main), 2026-12-27, on the main weights w0
(dh.py: 60.3 / 2.66 / -12.4). Sections (SEC env, comma list):
  415 without 2020: stats of the main vs the stack alone, and a refit (same objective) with 2020 out of the fit window; weights moving
      > 25% vs the control refit (full IS) = fragile
  416 fit on 2022-25 (Sharpe bar = w0's Sharpe there), test on 2020-21: Sharpe of the refit vs w0 vs the stack alone
  417 paired 4-week block bootstrap of weekly returns (5,000 draws): 5th-percentile Sharpe and CAGR, main vs stack alone
  418 shares-leg survivorship: the live leg's universe (backend swing_scanner.pit_top: top 100 by prior-year dollar volume, $5B+
      revenue, delisted names kept) vs an independent point-in-time list (engine/.cache/top100_pit.json, top 100 by market cap,
      daily); trades regenerated with the swing_dump.py pullback10 rules on cached bars for both
  419 buyback leg with market cap = prior-session close x last SEC cover-page shares (dei EntityCommonStockSharesOutstanding, cover
      date >= 10 days before the filing) instead of the buyback panel's quarter-end cap
  420 one-session lag on overlay entries: shares leg (enter at the open one session later, same holding), buyback (day-2 open to
      close), BTC legs (position one more session late); each vs a control rebuilt the same way without the lag
  421 doubled spreads and fees every day (414's parts), main vs the stack alone with its put-sale spread doubled
  422 calendar years and VIX terciles (prior close), main vs stack alone
  423 each overlay without its 10 best trades / events / episodes
  424 blocked: no IBKR paper fills on disk
  425 weights perturbed +-20% one at a time and in 200 random joint draws; share within 0.1 Sharpe of the main (< 70% = fragile)
Usage: SEC=415,416 deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100d/n415_425_robust.py"""
import os, sys, glob, json, time, urllib.request
exec(open('engine/experiments/ideas100d/dh.py').read())
import engine.data as DA
SEC = os.environ.get('SEC', '415,416,417,418,419,420,421,422,423,424,425').split(',')
Ov0, Av0, Gv0 = O0.to_numpy(float), A0.to_numpy(float), np.asarray(G0, float)
Ov, Av = Ov0.copy(), Av0.copy(); setG(G0)
IS0, SH0 = IS.copy(), SHIS
SA = pd.Series(Gv0, ix)                                             # stack alone, excess over bills
yrs_ = (ix[-1] - ix[0]).days / 365.25
ci = {c: i for i, c in enumerate(COLS)}
print("main weights: " + ", ".join(f"{c} {w:.2f}" for c, w in W.items() if w > 0))


def ew(w, O=None, A=None, G=None, cost=2e-4):
    O = Ov0 if O is None else O; A = Av0 if A is None else A; G = Gv0 if G is None else G
    s = np.clip(1 - A @ w, 0, 1)
    return pd.Series(O @ w + s * G - np.abs(np.diff(s, prepend=s[0])) * cost, ix)


def swap(cols):                                                     # {column: (O series, A series)} -> arrays
    O, A = O0.copy(), A0.copy()
    for c, (o, a) in cols.items():
        O[c] = pd.Series(o).reindex(ix).fillna(0).to_numpy(); A[c] = pd.Series(a).reindex(ix).fillna(0).to_numpy()
    return O.to_numpy(float), A.to_numpy(float)


def ca(e, m=slice(None)):
    return cagr((e + bill)[m]), sh(e[m])


def cbars(t):
    fs = glob.glob(f'engine/.cache/bars/{t}_*_*.parquet')
    fs = [f for f in fs if f.split('/')[-1].rsplit('_', 2)[0] == t]
    if not fs: return None
    df = pd.read_parquet(max(fs, key=lambda f: (f.rsplit('_', 1)[1], -len(f))))
    df.index = pd.to_datetime(df.index).normalize()
    df = df[~df.index.duplicated()].sort_index()
    return df if len(df) else None


print(f"evaluator check: ew(w0) vs EB max abs diff {(ew(w0) - EB).abs().max():.1e}; peak overlay use {(Av0 @ w0).max():.2f}")
print(f"stack alone: full {ca(SA)[0]:.1%} / {ca(SA)[1]:.2f}; IS {ca(SA, IS)[0]:.1%} / {ca(SA, IS)[1]:.2f}; OOS {ca(SA, ~IS)[0]:.1%} / {ca(SA, ~IS)[1]:.2f}")
dsum("main vs stack alone", EB, SA)


def wtab(lbl, w, ref):
    rows, frag = [], []
    for c in COLS:
        a, b = w[ci[c]], ref[ci[c]]
        if max(a, b) < .005: continue
        rel = (a - b) / b if b > 0 else np.inf
        if b >= .02 and abs(rel) > .25 or b < .02 and a >= .02: frag.append(c)
        rows.append(f"{c} {b:.2f}->{a:.2f}" + (f" ({rel:+.0%})" if np.isfinite(rel) else " (new)"))
    print(f"    {lbl}: " + ", ".join(rows) + f" | moved > 25%: {', '.join(frag) or 'none'}")
    return frag


FEAS = np.ones(len(ix), bool)                                      # no-margin check on every day (fit2 checks the fit window only)


def fit2(obj, w):                                                   # mix_sweep.fit2 with the peak-use check over FEAS, not just IS
    best = obj(ev(w, m=IS))
    while True:
        moved = False
        for i in range(len(w)):
            for d in (.02, -.02):
                v = w.copy(); v[i] = min(max(v[i] + d, 0), 1)
                if v[i] == w[i] or (Av0[FEAS] @ v).max() > 1: continue
                f = obj(ev(v, m=IS))
                if f > best + 1e-9: w, best, moved = v, f, True
        if not moved: return w


def refit(mask, starts=None):
    global IS, SHIS
    IS = mask; SHIS = sh(EB[mask])
    w, note = fitw([w0] if starts is None else starts)
    IS = IS0; SHIS = SH0
    return w, note


# ---------------------------------------------------------------- 415
if '415' in SEC:
    print("\n== 415 without 2020")
    m = ix.year != 2020
    for lbl, e in (('main', EB), ('stack alone', SA)):
        print(f"  {lbl:12s} ex-2020 full {ca(e, m)[0]:.1%} / {ca(e, m)[1]:.2f} | IS ex-2020 (2021-23) {ca(e, m & IS0)[0]:.1%} / {ca(e, m & IS0)[1]:.2f} | "
              f"2020 alone {ca(e, ~m)[0]:.1%} / {ca(e, ~m)[1]:.2f}")
    wc, nc = refit(IS0)
    wx, nx = refit(IS0 & m)
    print(f"  control refit (IS 2020-23){nc}; refit without 2020 (IS 2021-23, Sharpe bar {sh(EB[IS0 & m]):.2f}){nx}")
    wtab("w0 -> control refit", wc, w0)
    f1 = wtab("w0 -> refit without 2020", wx, w0)
    f2 = wtab("control refit -> refit without 2020", wx, wc)
    wcs, _ = refit(IS0, []); wxs, _ = refit(IS0 & m, [])
    print("  from-scratch fits (constant starts 0 / .04 + max Sharpe only, no w0 start):")
    wtab("w0 -> scratch fit IS 2020-23", wcs, w0)
    f3 = wtab("scratch fit IS 2020-23 -> scratch fit IS 2021-23", wxs, wcs)
    dsum("415 scratch fit IS 2021-23 vs scratch fit IS 2020-23", ew(wxs), ew(wcs))
    print(f"    scratch fits: peak use {(Av0 @ wcs).max():.2f} / {(Av0 @ wxs).max():.2f}; OOS {ca(ew(wcs), ~IS0)[0]:.1%} / {ca(ew(wcs), ~IS0)[1]:.2f} vs "
          f"{ca(ew(wxs), ~IS0)[0]:.1%} / {ca(ew(wxs), ~IS0)[1]:.2f}; moved > 25%: {', '.join(f3) or 'none'}")
    ec, ex_ = ew(wc), ew(wx)
    dsum("415 control refit (IS 2020-23)", ec)
    dsum("415 refit without 2020", ex_)
    for lbl, e in (('control refit', ec), ('refit without 2020', ex_)):
        print(f"    {lbl}: ex-2020 {ca(e, m)[0]:.1%} / {ca(e, m)[1]:.2f}; OOS {ca(e, ~IS0)[0]:.1%} / {ca(e, ~IS0)[1]:.2f}; peak use {(Av0 @ (wc if lbl[0] == 'c' else wx)).max():.2f}")
    print(f"  415 verdict: weights moving > 25% (vs w0: {len(f1)}, vs control refit: {len(f2)}) -> {'FRAGILE' if f2 else 'robust'}")

# ---------------------------------------------------------------- 416
if '416' in SEC:
    print("\n== 416 fit on 2022-25, test on 2020-21")
    mf = (ix.year >= 2022) & (ix.year <= 2025); mt = ix.year <= 2021
    wf, nf = refit(mf)
    print(f"  refit on 2022-25 (Sharpe bar {sh(EB[mf]):.2f}){nf}")
    wtab("w0 -> 2022-25 fit", wf, w0)
    wfs, nfs = refit(mf, []); wtab("w0 -> 2022-25 scratch fit (no w0 start)", wfs, w0); efs = ew(wfs)
    print(f"  2022-25 scratch fit{nfs}: 2020-21 (test) {ca(efs, mt)[0]:.1%} / {ca(efs, mt)[1]:.2f} | 2022-25 {ca(efs, mf)[0]:.1%} / {ca(efs, mf)[1]:.2f} | "
          f"full {ca(efs)[0]:.1%} / {ca(efs)[1]:.2f} | peak use {(Av0 @ wfs).max():.2f}")
    ef = ew(wf)
    for lbl, e in (('w0 (main)', EB), ('2022-25 fit', ef), ('stack alone', SA)):
        print(f"  {lbl:12s} 2020-21 (test) {ca(e, mt)[0]:.1%} / {ca(e, mt)[1]:.2f} | 2022-25 (fit) {ca(e, mf)[0]:.1%} / {ca(e, mf)[1]:.2f} | "
              f"full {ca(e)[0]:.1%} / {ca(e)[1]:.2f}")
    d = ca(ef, mt)[1] - ca(EB, mt)[1]
    print(f"  416 verdict: test-window Sharpe of the 2022-25 fit vs w0 {d:+.2f}, vs stack alone {ca(ef, mt)[1] - ca(SA, mt)[1]:+.2f}")

# ---------------------------------------------------------------- 417
if '417' in SEC:
    print("\n== 417 paired 4-week block bootstrap of weekly returns, 5,000 draws")
    wk = ix.to_period('W-FRI')
    wr = lambda x: ((1 + x).groupby(wk).prod() - 1).to_numpy()
    WM, WS, WB = wr(EB + bill), wr(SA + bill), wr(bill)
    n = len(WM); nb = int(np.ceil(n / 4)); rng = np.random.default_rng(417)
    st_ = rng.integers(0, n - 3, size=(5000, nb)); J = (st_[:, :, None] + np.arange(4)).reshape(5000, -1)[:, :n]

    def bs(Wr):
        R = Wr[J]; X = R - WB[J]
        return X.mean(1) / X.std(1) * 52 ** .5, np.prod(1 + R, 1) ** (52 / n) - 1
    sm, cm = bs(WM); ss, cs = bs(WS)
    print(f"  weeks {n}; point: main Sharpe {WM.mean() / WM.std() * 0 + (WM - WB).mean() / (WM - WB).std() * 52 ** .5:.2f}, "
          f"stack {(WS - WB).mean() / (WS - WB).std() * 52 ** .5:.2f}")
    for lbl, a, b in (('Sharpe', sm, ss), ('CAGR', cm, cs)):
        q = lambda v: " / ".join(f"{x:.2f}" if lbl == 'Sharpe' else f"{x:.1%}" for x in np.percentile(v, [5, 50, 95]))
        print(f"  {lbl:6s} p5 / p50 / p95: main {q(a)} | stack alone {q(b)} | main - stack {q(a - b)} | main > stack in {(a > b).mean():.1%} of draws")

# ---------------------------------------------------------------- shares-leg helpers (418, 420, 423)
sys.path.insert(0, 'backend')


def cap20(T):
    keep, open_ = np.zeros(len(T), bool), []
    for i in T.sort_values('d_in', kind='stable').index:
        open_ = [x for x in open_ if x > T.d_in[i]]
        if len(open_) < 20: keep[i] = True; open_.append(T.d_out[i])
    return keep


def leg(T):
    T = T.assign(d_in=pd.to_datetime(T.d_in), d_out=pd.to_datetime(T.d_out))
    TTm, Mm = mat(T); km = cap20(TTm)
    Mk = Mm[km]; nop = (Mk != 0).sum(0)
    return pd.Series(.5 * Mk.sum(0) - nop / 20 * bill.to_numpy(), ix), pd.Series(nop / 20, ix), TTm, km


TT0 = TT.assign(d_in=pd.to_datetime(TT.d_in), d_out=pd.to_datetime(TT.d_out))
O_b, A_b, _, _ = leg(TT0)
print(f"\nrebuilt shares leg vs harness: O max abs diff {(O_b - O0['shares']).abs().max():.1e}, A {(A_b - A0['shares']).abs().max():.1e}")
dA = (A_b - A0['shares']); print(f"  A differs on {(dA.abs() > 1e-9).sum()} days (first {dA[dA.abs() > 1e-9].index[:3].strftime('%Y-%m-%d').tolist()}); "
                                  f"swaps below add (rebuilt - rebuilt baseline) to the harness leg so the baseline stays exact")
dl = lambda o, a: (O0['shares'] + o - O_b, (A0['shares'] + a - A_b).clip(0, 1))


def shares_main(T, base=None):
    o, a, TTm, km = leg(T)
    O, A = swap({'shares': dl(o, a)})
    return ew(w0, O, A), TTm, km


# ---------------------------------------------------------------- 418
if '418' in SEC:
    print("\n== 418 shares-leg survivorship: live universe (pit_top, dollar volume) vs point-in-time top 100 by market cap")
    from swing_scanner import scan
    from exits import days as xdays
    try:
        from swing_scanner import pit_top
        TOP = pit_top(100)
        print(f"  pit_top(100) from the DB: years {min(TOP)}-{max(TOP)}, names {len(set().union(*TOP.values()))}")
    except Exception as x:
        TOP = None; print(f"  pit_top unavailable ({type(x).__name__}: {str(x)[:120]})")
    PJ = json.load(open('engine/.cache/top100_pit.json'))
    PJ = {pd.Timestamp(d): set(v) for d, v in PJ.items() if v}
    PD = pd.DatetimeIndex(sorted(PJ))
    inj = lambda t, d: (lambda j: j >= 0 and t in PJ[PD[j]])(PD.searchsorted(d, side='right') - 1)
    alias = lambda t: {'FB_old': 'META', 'FB': 'META', 'GOOG': 'GOOGL', 'FISV_old': 'FI', 'FISV': 'FI'}.get(t, t)
    # survivorship facts of the live trades
    last = {t: (cbars(t).index[-1] if cbars(t) is not None else None) for t in TT0.t.unique()}
    gone = sorted(t for t, d in last.items() if d is not None and d < pd.Timestamp('2026-11-01'))
    print(f"  live shares-leg trades (2020+): {len(TT0)} on {TT0.t.nunique()} names; names whose bars end before 2026-11: {', '.join(gone)}")
    mem = np.array([inj(alias(t), d) for t, d in zip(TT0.t, TT0.d_in)])
    _, _, TTm0, km0 = leg(TT0)
    memk = np.array([inj(alias(t), d) for t, d in zip(TTm0.t, TTm0.d_in)])
    print(f"  trades whose name is in the market-cap top 100 at entry: {mem.mean():.0%} of all, {memk[km0].mean():.0%} of the 20-slot kept "
          f"({(~memk[km0]).sum()} kept trades outside); outside names: {', '.join(sorted(set(TTm0.t[km0][~memk[km0]])))}")
    e_drop, _, _ = shares_main(TT0[mem].reset_index(drop=True))
    dsum("418 live trades, drop names outside the cap top 100", e_drop)

    def gen(names, member):
        rows, miss = [], []
        for t in sorted(names):
            b = cbars(t)
            if b is None or len(b) < 300: miss.append(t); continue
            b = b.dropna(subset=['adj_close', 'adj_open'])
            C = b.adj_close.astype(float); o, h, l, c = (b[x].astype(float).values for x in ('adj_open', 'adj_high', 'adj_low', 'adj_close'))
            for d, _, rule, *_ in scan(t, C, len(C)):
                if '4%' not in rule: continue
                d = pd.Timestamp(d); s = C.index.get_loc(d)
                if d.year < 2019 or s < 252 or s + 32 > len(c) or not member(t, d): continue
                i = next((j for j in range(s + 1, s + 11) if j + 22 <= len(c) and c[j] <= .97 * c[s]), None)
                if i is None or i + 1 >= len(c): continue
                n = xdays(o, h, l, i, 21, .2, -9); din = C.index[i + 1]
                if din < pd.Timestamp('2020-01-01'): continue
                path = c[i + 1:i + n + 1] / o[i + 1]
                rows.append(dict(t=t, d_in=din, d_out=C.index[i + n], r=path[-1] - 1, path=" ".join(f"{x:.5f}" for x in path)))
        return pd.DataFrame(rows), miss
    if TOP is not None:
        GC, missc = gen(set().union(*TOP.values()), lambda t, d: t in TOP.get(d.year, ()))
        have = set(zip(TT0.t, TT0.d_in)); got = set(zip(GC.t, GC.d_in))
        print(f"  generator on the live universe: {len(GC)} trades (no bars: {len(missc)} {', '.join(missc[:12])}); matches live trades "
              f"{len(have & got)} of {len(have)}; only generated {len(got - have)}, only live {len(have - got)}")
        e_gc, _, _ = shares_main(GC)
        dsum("418 control: regenerated live universe", e_gc)
    else:
        GC, e_gc = None, EB
    names = set().union(*PJ.values()) | set(TT0.t)
    GJ, missj = gen(names, lambda t, d: inj(alias(t), d))
    print(f"  generator on the market-cap top 100: {len(GJ)} trades on {GJ.t.nunique()} names (no bars: {len(missj)} {', '.join(missj[:20])})")
    if GC is not None:
        a, b = set(zip(GJ.t, GJ.d_in)), set(zip(GC.t, GC.d_in))
        print(f"    shared with the regenerated live universe {len(a & b)}, only cap list {len(a - b)}, only live list {len(b - a)}")
    e_gj, TTj, kj = shares_main(GJ)
    dsum("418 market-cap top 100 universe vs baseline", e_gj)
    dsum("418 market-cap top 100 universe vs regenerated control", e_gj, e_gc)
    dc = 100 * (ca(e_gj)[0] - ca(e_gc)[0])
    print(f"  418 verdict: full CAGR market-cap universe minus regenerated live universe {dc:+.1f} points "
          f"({'RE-BASE (> 5 points)' if dc < -5 else 'within 5 points'})")

# ---------------------------------------------------------------- buyback events (419, 420, 423)
E = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed'])
EALL = E.dropna(subset=['oc']).copy()
spy = DA.bars('SPY'); spy.index = pd.to_datetime(spy.index).normalize(); SOC = (spy.close / spy.open - 1)


def bbev(E):
    E = E.copy(); E['td'] = ix[np.minimum(ix.searchsorted(E.filed) + 1, len(ix) - 1)]
    E = E[E.filed >= ix[0] - pd.Timedelta(days=5)].reset_index(drop=True)
    E['x'] = E.oc + SOC.reindex(E.td).values - .001 - bill.reindex(E.td).values
    return E


EB0 = bbev(EALL[(EALL.sz >= .05) & (EALL.mcap >= 1e9)])
old = EB0.groupby('td').x.mean().reindex(ix).fillna(0)
chk = (O0['buyback'] - old)[old != 0]
print(f"\nbuyback events {len(EB0)}; harness leg minus rebuilt mean x on event days: max abs {chk.abs().max():.1e}")


def bbleg(Ev, col='x', td='td'):
    g = Ev.groupby(td)[col]
    o = O0['buyback'] - old + g.mean().reindex(ix).fillna(0)
    return o, (g.size().reindex(ix).fillna(0) > 0).astype(float)


# ---------------------------------------------------------------- 419
if '419' in SEC:
    print("\n== 419 buyback leg with market cap = prior close x last cover-page shares")
    pn = pd.read_csv('engine/.cache/backend/bb/buyback_panel.csv', usecols=['t', 'cik']).dropna().drop_duplicates('t', keep='last')
    CIK = dict(zip(pn.t, pn.cik.astype(int)))
    cand = EALL[(EALL.filed >= ix[0] - pd.Timedelta(days=5)) & (EALL.sz >= .02) & (EALL.mcap >= 4e8)].copy()
    UA = 'rotation research william2@webisoft.com'

    def dei(cik):
        fp = f'engine/.cache/edgar/dei_shares/{int(cik)}.parquet'
        if os.path.exists(fp): return pd.read_parquet(fp)
        if os.environ.get('FETCH') != '1': return None
        time.sleep(.35)
        try:
            j = json.loads(urllib.request.urlopen(urllib.request.Request(
                f'https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/dei/EntityCommonStockSharesOutstanding.json',
                headers={'User-Agent': UA}), timeout=30).read())
            s = pd.DataFrame([dict(end=u['end'], val=u['val']) for v in j['units'].values() for u in v], columns=['end', 'val'])
        except Exception:
            s = pd.DataFrame(columns=['end', 'val'])
        os.makedirs(os.path.dirname(fp), exist_ok=True); s.to_parquet(fp)
        return s
    m2, src = [], []
    for r in cand.itertuples():
        c = CIK.get(r.ticker); s = dei(c) if c is not None else None; b = cbars(r.ticker)
        if s is None or not len(s) or b is None: m2.append(np.nan); src.append('missing'); continue
        s = s.assign(end=pd.to_datetime(s.end)).groupby('end').val.sum().sort_index()
        s = s[s.index <= r.filed - pd.Timedelta(days=10)]
        px = b.close[b.index < r.filed.normalize()]
        if not len(s) or not len(px): m2.append(np.nan); src.append('missing'); continue
        m2.append(float(px.iloc[-1]) * float(s.iloc[-1])); src.append('ok')
    cand['mcap2'] = m2; cand['sz2'] = cand.auth / cand.mcap2
    ok = cand.mcap2.notna()
    print(f"  candidate filings (sz >= 2%, panel cap >= $0.4B) {len(cand)}; point-in-time cap computed {ok.sum()} "
          f"(missing cik / shares / bars {(~ok).sum()}); ratio new / panel cap median {(cand.mcap2 / cand.mcap)[ok].median():.2f}, "
          f"p10 {(cand.mcap2 / cand.mcap)[ok].quantile(.1):.2f}, p90 {(cand.mcap2 / cand.mcap)[ok].quantile(.9):.2f}")
    cand['mc'] = cand.mcap2.fillna(cand.mcap); cand['sc'] = cand.auth / cand.mc
    sel0 = (cand.sz >= .05) & (cand.mcap >= 1e9); sel1 = (cand.sc >= .05) & (cand.mc >= 1e9)
    print(f"  live events with a point-in-time cap: {(sel0 & ok).sum()} of {sel0.sum()}")
    print(f"  events: panel cap {sel0.sum()}, point-in-time cap {sel1.sum()}; dropped {(sel0 & ~sel1).sum()}, added {(sel1 & ~sel0).sum()}")
    E1 = bbev(cand[sel1]); Ed, Ea = bbev(cand[sel0 & ~sel1]), bbev(cand[sel1 & ~sel0])
    for lbl, g in (('dropped', Ed), ('added', Ea)):
        if len(g): print(f"    {lbl}: n {len(g)} (IS {(g.td < '2024').sum()}), mean x {g.x.mean():+.2%}, median {g.x.median():+.2%}, win {(g.x > 0).mean():.0%}")
    o, a = bbleg(E1); O, A = swap({'buyback': (o, a)})
    dsum(f"419 buyback with point-in-time cap ({len(E1)} events)", ew(w0, O, A))

# ---------------------------------------------------------------- 420
if '420' in SEC:
    print("\n== 420 one-session lag on overlay entries (each vs a control rebuilt the same way)")
    rows_c, rows_l, kept = [], [], 0
    for r in TT0.itertuples():
        p = np.array(r.path.split(), float); n = len(p); b = cbars(r.t); ok = False
        if b is not None:
            b = b.dropna(subset=['adj_close', 'adj_open'])
            if r.d_in in b.index:
                i = b.index.get_loc(r.d_in); c, o = b.adj_close.to_numpy(float), b.adj_open.to_numpy(float)
                if i + n + 1 <= len(b):
                    pc, pl = c[i:i + n] / o[i], c[i + 1:i + n + 1] / o[i + 1]; ok = np.abs(pc - p).max() < .03
        if ok:
            kept += 1
            rows_c.append(dict(t=r.t, d_in=b.index[i], d_out=b.index[i + n - 1], r=pc[-1] - 1, path=" ".join(f"{x:.5f}" for x in pc)))
            rows_l.append(dict(t=r.t, d_in=b.index[i + 1], d_out=b.index[i + n], r=pl[-1] - 1, path=" ".join(f"{x:.5f}" for x in pl)))
        else:
            for R in (rows_c, rows_l): R.append(dict(t=r.t, d_in=r.d_in, d_out=r.d_out, r=r.r, path=r.path))
    Tc, Tl = pd.DataFrame(rows_c), pd.DataFrame(rows_l)
    print(f"  shares: {kept} of {len(TT0)} trades rebuilt from cached bars (rest unchanged in both); trade mean control {Tc.r.mean():+.2%}, "
          f"lagged {Tl.r.mean():+.2%}")
    oc_, ac_, _, _ = leg(Tc); ol_, al_, _, _ = leg(Tl); oc_, ac_ = dl(oc_, ac_); ol_, al_ = dl(ol_, al_)
    # buyback: stock open->close on the entry day vs one session later
    Eb = EB0.copy(); xs = []
    for r in Eb.itertuples():
        b = cbars(r.ticker); v = (np.nan, np.nan)
        if b is not None:
            j = b.index.searchsorted(r.td)
            if j + 1 < len(b) and b.index[j] == r.td:
                v = (b.close.iloc[j] / b.open.iloc[j] - 1, b.close.iloc[j + 1] / b.open.iloc[j + 1] - 1, b.index[j + 1])
        xs.append(v if len(v) == 3 else (np.nan, np.nan, pd.NaT))
    Eb['oc0'], Eb['oc1'], Eb['td1'] = zip(*xs)
    raw = Eb.oc + SOC.reindex(Eb.td).values; okb = Eb.oc0.notna() & ((Eb.oc0 - raw).abs() < .01)
    print(f"  buyback: {okb.sum()} of {len(Eb)} events with bars matching the leg's open->close (|diff| < 1%); day-1 mean {Eb.oc0[okb].mean():+.2%}, "
          f"day-2 mean {Eb.oc1[okb].mean():+.2%}")
    Eb['td1'] = Eb.td1.where(okb, Eb.td)
    Eb['xc'] = np.where(okb, Eb.oc0 - .001 - bill.reindex(Eb.td).values, Eb.x)
    Eb['xl'] = np.where(okb, Eb.oc1 - .001 - bill.reindex(pd.DatetimeIndex(Eb.td1)).values, Eb.x)
    obc, abc = bbleg(Eb, 'xc'); obl, abl = bbleg(Eb, 'xl', 'td1')
    # BTC legs: US-session BTC returns x position (control) vs position one session later
    pb = pd.read_parquet('engine/.cache/onchain_btc/cm_btc.parquet').PriceUSD.dropna(); pb.index = pd.to_datetime(pb.index).tz_localize(None).normalize()
    rus = (pb.reindex(ix.union(pb.index)).ffill().reindex(ix)).pct_change().fillna(0)
    btc_c, btc_l = {}, {}
    for k_ in BL:
        p = B['pos ' + k_]
        for D_, pp in ((btc_c, p), (btc_l, p.shift(1).fillna(0))):
            D_[k_] = (pp * rus - pp.diff().abs().fillna(0) * 3e-3 - pp * bill, pp)
        print(f"  {k_}: control vs harness leg corr {np.corrcoef(btc_c[k_][0], B[k_] - p * bill)[0, 1]:.3f}, summed {btc_c[k_][0].sum():+.1%} vs "
              f"{(B[k_] - p * bill).sum():+.1%}; lagged summed {btc_l[k_][0].sum():+.1%}")
    parts = {'shares': ({'shares': (oc_, ac_)}, {'shares': (ol_, al_)}), 'buyback': ({'buyback': (obc, abc)}, {'buyback': (obl, abl)}),
             'BTC legs': (btc_c, btc_l)}
    allc, alll = {}, {}
    for nm, (c_, l_) in parts.items():
        allc.update(c_); alll.update(l_)
        ec = ew(w0, *swap(c_)); el = ew(w0, *swap(l_))
        dsum(f"420 control rebuild ({nm}) vs baseline", ec)
        dsum(f"420 {nm} lagged one session vs control", el, ec)
    ec = ew(w0, *swap(allc)); el = ew(w0, *swap(alll))
    dsum("420 all three lagged vs control", el, ec)
    print(f"  420: bull call, noise band, rsi2, CEF unchanged (fixed slices; bull call entries come from the stack's own option chain)")

# ---------------------------------------------------------------- 421
if '421' in SEC:
    print("\n== 421 doubled spreads and fees every day: main vs stack alone")
    Bq = pd.read_parquet('engine/.cache/btc_legs.parquet').reindex(ix).fillna(0)
    TGT = np.clip(1 - Av0 @ w0, 0, 1); ds = np.abs(np.diff(TGT, prepend=TGT[0]))
    Tk = TT[k]; ent = pd.to_datetime(Tk.d_in).value_counts().reindex(ix).fillna(0).to_numpy()
    ext_ = pd.to_datetime(Tk.d_out).value_counts().reindex(ix).fillna(0).to_numpy()
    fri = ix.weekday == 4
    extra = (ds * 2e-4 + W['buyback'] * 1e-3 * A0['buyback'].to_numpy()
             + sum(W[c] * 3e-3 * Bq['pos ' + c].diff().abs().fillna(0).to_numpy() for c in BL)
             + W['shares'] * .05 * 5e-4 * (ent + ext_) + TGT * 3.4e-4 * fri)
    M2, S2 = EB - extra, SA - 3.4e-4 * fri
    print(f"  extra cost main {extra.sum() / yrs_ * 100:.2f} points/yr summed, stack alone {(3.4e-4 * fri).sum() / yrs_ * 100:.2f}")
    dsum("421 main 2x vs baseline", M2)
    dsum("421 stack alone 2x vs stack alone", S2, SA)
    dsum("421 main 2x vs stack alone 2x", M2, S2)
    dsum("421 main vs stack alone (1x, reference)", EB, SA)

# ---------------------------------------------------------------- 422
if '422' in SEC:
    print("\n== 422 by calendar year and VIX tercile (prior close): main vs stack alone")
    for y in sorted(set(ix.year)):
        m = ix.year == y; a, b = ca(EB, m), ca(SA, m)
        print(f"  {y}: main {a[0]:6.1%} / {a[1]:5.2f} | stack alone {b[0]:6.1%} / {b[1]:5.2f} | diff {100 * (a[0] - b[0]):+6.1f} / {a[1] - b[1]:+.2f}"
              + ("  <-- main below stack alone by > 5 points" if a[0] - b[0] < -.05 else ""))
    vx = pv(P.fred('VIXCLS').dropna()); q1, q2 = np.nanquantile(vx, [1 / 3, 2 / 3])
    for lbl, m in ((f'VIX < {q1:.1f}', vx < q1), (f'VIX {q1:.1f}-{q2:.1f}', (vx >= q1) & (vx < q2)), (f'VIX >= {q2:.1f}', vx >= q2)):
        m = m.to_numpy(bool); a, b = ca(EB, m), ca(SA, m)
        print(f"  {lbl:14s} days {m.sum()}: main {a[0]:6.1%} / {a[1]:5.2f} | stack alone {b[0]:6.1%} / {b[1]:5.2f} | diff {100 * (a[0] - b[0]):+6.1f} / {a[1] - b[1]:+.2f}")

# ---------------------------------------------------------------- 423
if '423' in SEC:
    print("\n== 423 each overlay without its 10 best trades / events / episodes")
    _, _, TTm, km = leg(TT0)
    kk = np.flatnonzero(km); top = kk[np.argsort(TTm.r.to_numpy()[kk])[-10:]]
    print(f"  shares: kept trades {len(kk)}; 10 best: {', '.join(f'{TTm.t[i]} {TTm.d_in[i]:%Y-%m} {TTm.r[i]:+.0%}' for i in top[::-1])}")
    _, Mm = mat(TTm); Mk = Mm[np.setdiff1d(kk, top)]; nop = (Mk != 0).sum(0)
    o, a = pd.Series(.5 * Mk.sum(0) - nop / 20 * bill.to_numpy(), ix), pd.Series(nop / 20, ix)
    res = {'shares': ew(w0, *swap({'shares': dl(o, a)}))}
    tb = EB0.x.nlargest(10).index
    print(f"  buyback: events {len(EB0)}; 10 best: {', '.join(f'{EB0.ticker[i]} {EB0.td[i]:%Y-%m} {EB0.x[i]:+.0%}' for i in tb)}")
    res['buyback'] = ew(w0, *swap({'buyback': bbleg(EB0.drop(tb))}))

    def runs(on):
        on = np.asarray(on, bool); st, out = None, []
        for i, v in enumerate(on):
            if v and st is None: st = i
            if not v and st is not None: out.append((st, i)); st = None
        if st is not None: out.append((st, len(on)))
        return out
    for c in COLS:
        if c in ('shares', 'buyback') or W[c] <= 0: continue
        if c in BL:
            x = (B[c] - B['pos ' + c] * bill).to_numpy(); ep = runs(B['pos ' + c].to_numpy() > 0)
        else:
            x = O0[c].to_numpy(); ep = runs(np.abs(x) > 1e-12)
        val = [x[s:e].sum() for s, e in ep]; tp = np.argsort(val)[-10:]
        o, a = O0[c].to_numpy().copy(), A0[c].to_numpy().copy()
        for j in tp: s, e = ep[j]; o[s:e] = 0; a[s:e] = 0 if c in BL else a[s:e]
        print(f"  {c}: weight {W[c]:.2f}, episodes {len(ep)}, 10 best summed {sum(val[j] for j in tp):+.1%} of {sum(val):+.1%}")
        res[c] = ew(w0, *swap({c: (pd.Series(o, ix), pd.Series(a, ix))}))
    for c, e in res.items():
        dsum(f"423 {c} without its 10 best", e)
        dsum(f"423 {c} without its 10 best vs stack alone", e, SA)

# ---------------------------------------------------------------- 424
if '424' in SEC:
    print("\n== 424 IBKR paper fills: BLOCKED (no paper-trading fills on disk; the TWS link is the live account, read-only API)")

# ---------------------------------------------------------------- 425
if '425' in SEC:
    print("\n== 425 weight perturbation (+-20%)")
    s0, c0 = ca(EB)[1], ca(EB)[0]; nz = [c for c in COLS if W[c] > 0]; rows = []
    for c in nz:
        for f_ in (.8, 1.2):
            w = w0.copy(); w[ci[c]] *= f_; e = ew(w)
            rows.append((f"{c} x{f_}", ca(e)[0], ca(e)[1], ca(e, IS)[1], ca(e, ~IS)[1], (Av0 @ w).max()))
    for r in rows:
        print(f"  {r[0]:28s} full {r[1]:.1%} / {r[2]:.2f} (d {r[2] - s0:+.2f}) | IS Sharpe {r[3]:.2f} | OOS {r[4]:.2f} | peak use {r[5]:.2f}")
    rng = np.random.default_rng(425); R = []
    for _ in range(200):
        w = w0 * rng.uniform(.8, 1.2, len(w0)); e = ew(w); R.append((ca(e)[0], ca(e)[1], ca(e, ~IS)[1], (Av0 @ w).max()))
    R = np.array(R)
    print(f"  200 joint draws: within 0.1 Sharpe of the main {(np.abs(R[:, 1] - s0) <= .1).mean():.0%}; Sharpe p5 / p50 / p95 "
          f"{np.percentile(R[:, 1], 5):.2f} / {np.median(R[:, 1]):.2f} / {np.percentile(R[:, 1], 95):.2f}; CAGR p5 / p95 "
          f"{np.percentile(R[:, 0], 5):.1%} / {np.percentile(R[:, 0], 95):.1%}; OOS Sharpe p5 {np.percentile(R[:, 2], 5):.2f}; "
          f"peak use > 1 in {(R[:, 3] > 1).mean():.0%} of draws")
    one = np.mean([abs(r[2] - s0) <= .1 for r in rows])
    print(f"  425 verdict: one-at-a-time within 0.1 Sharpe {one:.0%}; joint {(np.abs(R[:, 1] - s0) <= .1).mean():.0%} -> "
          f"{'FRAGILE (< 70%)' if min(one, (np.abs(R[:, 1] - s0) <= .1).mean()) < .7 else 'robust'}")
