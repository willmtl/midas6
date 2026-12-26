"""Ideas 79-92, 95, 96, 100 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26, on the main strategy (bh.py harness, main weights
w0, rerun live stack, no leverage; n41_52_alloc.py run() / scaled(); n68_75.py sleeve() = min(cap x gate, free capital), 10 bp per unit;
new legs take capital from the stack). Signals are known the day before (pv = forward-fill to sessions, shift 1); monthly BLS / PPI
prints get a 45-day lag after month-end (mon()).
  79 Wikipedia pageviews "Avian influenza" + "Influenza A virus subtype H5N1": 7-day sum > 3x its trailing 365-day median -> CALM sleeve
     for 60 sessions; alone and OR the egg-price gate. Kill: spikes without an egg-price move > half the time.
  80 egg price / feed cost (PPI prepared animal feeds; corn + soybean meal as a check) 3-month change > +20% -> CALM, vs egg alone.
  81 BLS average-price scan (FRED APU) -> single dominant producers, 3-month change > +20% rule, IS-only t-test, Bonferroni.
  82 lumber PPI (WPU081) 3-month change < 0 -> ITB 5% capped at free capital; controls: same gate with zero excess, ungated ITB.
  84 buyback filter: keep names whose dei share count fell over the prior two filings (period end <= filed - 45 days).
  85 Reg SHO threshold list (prior day): skip shares-leg and buyback entries.  86 dividend cut (< 0.9x prior, ex-date in the 60 days
     before entry): skip shares-leg entries.  Shares leg re-slotted (20 slots, first-come) after the skips.
  88 crash-breadth washout (share of liquid stocks down > 10% in a day, top 1% of days): overlays back to x1 for 10 sessions while the
     VIX/VIX3M gate is on, vs the gate alone.  89 new 52-week-low share spike -> shares-leg entries in the next 5 sessions x1.5.
  90 MSTR or COIN borrow fee > 2x its 20-day median -> ungated BTC sleeve x0.5 for 10 sessions.
  91 10- / 30-year auction tail proxy (high yield - same-day constant-maturity close yield > 2 bp; proxy, no when-issued data) ->
     overlays x0.5 next session.  92 SOFR - IORB (IOER before 2021-07-29) > 5 bp -> overlays x0.5.
  95 Wikipedia "Bitcoin" 7-day views in the top decile of the trailing 365 days -> ungated BTC sleeve x0.5.
  96 Wikipedia "Stock market crash" 7-day views > 3x trailing 365-day median -> overlays x0.5, alone and OR VIX/VIX3M.
  100 10-year real yield (DFII10) 63-session change <= 0 -> GLD 10% capped at free capital, vs ungated GLD.
SEC=79,80,... runs a subset (default: all).
  deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -u -W ignore engine/experiments/ideas100c/n78_100.py"""
import os, glob
src = open('engine/experiments/ideas100c/n68_75.py').read()
exec(src[:src.index("# ---------------------------------------------------------------- 68")])
SEC = set(os.environ.get('SEC', '79,80,81,82,84,85,86,88,89,90,91,92,95,96,100').split(','))
C_ = 'engine/.cache/'


def fz(s):
    """FRED series: csv on disk (P.fred) or the newest data.fred parquet."""
    try:
        return P.fred(s).dropna()
    except Exception:
        fs = sorted(glob.glob(f'{C_}fred/{s}_*.parquet'))
        if not fs:
            raise FileNotFoundError(s)
        v = pd.read_parquet(fs[-1]); return v.set_index(pd.to_datetime(v['date']))['value'].astype(float).dropna()


def monthly(s):
    s = s.copy(); s.index = pd.to_datetime(s.index); return s.resample('MS').first().dropna()


def latch(flag, n):
    """flag on ix (bool): on for n sessions from each True."""
    a = flag.astype(bool).to_numpy(); out = np.zeros(len(a), bool); last = -10 ** 9
    for i, v in enumerate(a):
        if v: last = i
        out[i] = i - last < n
    return pd.Series(out, ix)


def views(*arts):
    s = sum(pd.read_parquet(f'{C_}wiki/views/{a}.parquet').set_index('date')['views'] for a in arts)
    s.index = pd.to_datetime(s.index); return s.asfreq('D').fillna(0)


def eps_of(g):
    g = g.astype(bool); st = ix[g & ~g.shift(1, fill_value=False)]; en = ix[g & ~g.shift(-1, fill_value=False)]
    return list(zip(st, en))


gO = lambda gate: {k: pd.Series(np.where(gate, .5, 1.), ix) for k in ACT}       # overlays x0.5 where gate


def cmp(lbl, e, ref, rl):
    judge(rl, e, ref); return e


# ---------------------------------------------------------------- shares leg / buyback rebuild helpers
if SEC & {'84', '85', '86', '89'}:
    s54 = open('engine/experiments/ideas100c/n54_65_risk.py').read()
    exec(s54[s54.index("# ---------------------------------------------------------------- buyback per name"):
             s54.index("# ---------------------------------------------------------------- 54")])
    TT_ = TT.reset_index(drop=True); DIN = pd.to_datetime(TT_.d_in).dt.normalize(); TKR = TT_.t.astype(str).to_numpy()

    def capx(cap, excl):
        keep, open_ = np.zeros(len(TT), bool), []
        for i in TT.sort_values('d_in', kind='stable').index:
            open_ = [o for o in open_ if o > TT.d_in[i]]
            if excl[i]:
                continue
            if len(open_) < cap:
                keep[i] = True; open_.append(TT.d_out[i])
        return keep

    def shares_oa(keep, mult=None):
        MKx = M[keep] * (1 if mult is None else mult[keep][:, None]); OPx = (M[keep] != 0) * (1 if mult is None else mult[keep][:, None])
        return (pd.Series(MKx.sum(0), ix) * .5 - pd.Series(OPx.sum(0), ix) / 20 * bill, pd.Series(OPx.sum(0), ix) / 20)

    k20 = capped(20); o_, a_ = shares_oa(k20)
    print(f"\nshares rebuild vs harness: max abs diff O {(o_ - O0['shares']).abs().max():.2e}, A {(a_ - A0['shares']).abs().max():.2e}; "
          f"{k20.sum()} of {len(TT)} trades taken")

    def excl_run(lbl, ex_sh=None, ex_bb=None):
        om, am = {}, {}
        if ex_sh is not None:
            kx = capx(20, ex_sh); om['shares'], am['shares'] = shares_oa(kx)
            print(f"  {lbl}: shares-leg trades excluded {int((ex_sh & k20).sum())} of {k20.sum()} taken ({int(ex_sh.sum())} of all signals); "
                  f"after re-slotting {kx.sum()} taken, {int((kx & ~k20).sum())} new; excluded taken trades' mean r {TT_.r[ex_sh & k20].mean():+.2%} "
                  f"vs all taken {TT_.r[k20].mean():+.2%}")
        if ex_bb is not None:
            om['buyback'], am['buyback'] = bbmod(np.where(ex_bb, 0., 1.))
            print(f"  {lbl}: buyback trades excluded {int(ex_bb.sum())} of {len(E)}; their mean excess {E.x[ex_bb].mean():+.2%} vs all {E.x.mean():+.2%}")
        return run(lbl, Om2=om, Am2=am)

# ---------------------------------------------------------------- 79
if '79' in SEC:
    print("\n=== 79: Wikipedia avian-flu pageviews as a CALM trigger ===")
    vw = views('Avian_influenza', 'Influenza_A_virus_subtype_H5N1'); s7 = vw.rolling(7).sum(); md = s7.rolling(365, min_periods=200).median()
    spk = (s7 > 3 * md) & (md > 0)
    sd = spk[spk].index; ep, last = [], None
    for t_ in sd:
        if last is None or (t_ - last).days > 90: ep.append(t_)
        last = t_
    m3e = egg.pct_change(3)
    rows = []
    for t_ in ep:
        w_ = m3e[(m3e.index >= t_ - pd.offsets.MonthBegin(1)) & (m3e.index <= t_ + pd.DateOffset(months=6))]
        hit = bool((w_ > .2).any()); fst = w_[w_ > .2].index.min() if hit else None
        rows.append((t_.date(), hit, None if fst is None else fst.date()))
    print(f"  spike episodes (gap > 90 days) {len(ep)}; with an egg 3m > +20% print within -1..+6 months: {sum(r[1] for r in rows)}")
    for r in rows: print(f"    {r[0]}  egg move {'yes, first month ' + str(r[2]) if r[1] else 'no'}")
    g79 = latch(pv(spk.astype(float)) > 0, 60)
    print(f"  gate on {g79.mean():.0%} of sessions, {trades(g79)} entries; egg gate {ga.mean():.0%} / {trades(ga)}; both on {(g79 & (ga > 0)).mean():.0%}")
    for lbl, gg in (('79a pageview gate alone', g79.astype(float)), ('79b pageview OR egg gate', np.maximum(g79.astype(float), ga))):
        c_, s_ = sleeve(gg, {'CALM': xr('CALM')}); e = run(f"{lbl}, CALM 12% capped", cols={'calm': (c_, s_)}, wx=[1.])
        cmp(lbl, e, E45, '45c CALM reference')

# ---------------------------------------------------------------- 80
if '80' in SEC:
    print("\n=== 80: egg price / feed cost ===")
    eggm = monthly(egg)
    for nm, parts in (('prepared animal feeds PPI (WPU029)', ['WPU029']), ('corn (WPU012202) + soybean meal (WPU06410132) half/half', ['WPU012202', 'WPU06410132'])):
        try:
            fd = sum(monthly(fz(s_)) / monthly(fz(s_)).dropna().iloc[0] for s_ in parts) / len(parts)
        except Exception as ex_:
            print(f"  {nm}: data missing ({ex_})"); continue
        rt_ = (eggm / fd).dropna(); g80 = pv(mon(rt_.pct_change(3) > .2))
        print(f"  {nm}: {rt_.index.min():%Y-%m}..{rt_.index.max():%Y-%m}; gate on {g80.mean():.0%} ({trades(g80)} entries) vs egg {ga.mean():.0%} "
              f"({trades(ga)}); overlap {((g80 > 0) & (ga > 0)).mean():.0%}; episodes " + ", ".join(f"{a:%Y-%m}..{b:%Y-%m}" for a, b in eps_of(g80 > 0)))
        c_, s_ = sleeve(g80, {'CALM': xr('CALM')}); e = run(f"80 egg/feed 3m > 20% ({parts[0]}), CALM 12% capped", cols={'calm': (c_, s_)}, wx=[1.])
        cmp('80', e, E45, '45c CALM reference')

# ---------------------------------------------------------------- 81
if '81' in SEC:
    print("\n=== 81: BLS average-price template scan ===")
    from statistics import NormalDist
    PAIRS = [('APU0000708111', 'CALM', 'eggs (reference, not counted)'), ('APU0000706111', 'PPC', 'whole chicken'), ('APU0000706111', 'SAFM', 'whole chicken'),
             ('APU0000FF1101', 'PPC', 'chicken breast'), ('APU0000FF1101', 'TSN', 'chicken breast'), ('APU0000704111', 'HRL', 'bacon'),
             ('APU0000703112', 'TSN', 'ground beef'), ('APU0000717311', 'SJM', 'coffee'), ('APU0000711211', 'FDP', 'bananas'),
             ('APU0000711211', 'DOLE', 'bananas'), ('APU0000702111', 'FLO', 'white bread'), ('APU0000718311', 'PEP', 'potato chips')]
    res = []
    for s_, tk, nm in PAIRS:
        try:
            pr = monthly(fz(s_)); px_ = P.px(tk)
        except Exception as ex_:
            print(f"  {nm} -> {tk}: data missing ({type(ex_).__name__} {ex_})"); continue
        gg = pv(mon(pr.pct_change(3) > .2)); xx = xr(tk); live = px_.reindex(ix).notna() & px_.reindex(ix).shift(1).notna()
        on = (gg > 0) & live
        a_, b_ = xx[on & IS], xx[on & ~IS]
        tst = a_.mean() / a_.std() * len(a_) ** .5 if len(a_) > 20 else np.nan
        res.append((s_, tk, nm, on.mean(), trades(on), len(a_), a_.mean() * 1e4 if len(a_) else np.nan, tst, b_.mean() * 1e4 if len(b_) else np.nan, len(b_)))
    R81 = pd.DataFrame(res, columns=['series', 'tk', 'item', 'on', 'entries', 'n_IS', 'IS_bp_day', 't_IS', 'OOS_bp_day', 'n_OOS'])
    ntest = int((R81.tk != 'CALM').sum()); zc = NormalDist().inv_cdf(1 - .05 / ntest / 2) if ntest else np.nan
    print(R81.round(2).to_string()); print(f"  tests {ntest}, Bonferroni two-sided 5% |t| > {zc:.2f} (daily t overstates: days in an episode are not independent)")
    surv = R81[(R81.tk != 'CALM') & (R81.t_IS > zc)]
    print("  survivors: " + (", ".join(f"{a} {b}" for a, b in zip(surv.item, surv.tk)) or 'none'))
    for _, rr in surv.iterrows():
        gg = pv(mon(monthly(fz(rr.series)).pct_change(3) > .2)); c_, s_ = sleeve(gg, {rr.tk: xr(rr.tk)})
        run(f"81 {rr.item} 3m > 20% -> {rr.tk} 12% capped", cols={'s81': (c_, s_)}, wx=[1.])

# ---------------------------------------------------------------- 82
if '82' in SEC:
    print("\n=== 82: lumber PPI falling -> ITB 5% (no margin) ===")
    lum = monthly(fz('WPU081')); g82 = pv(mon(lum.pct_change(3) < 0))
    print(f"  gate on {g82.mean():.0%} of sessions, {trades(g82)} entries; ITB per-$1 excess on gate days IS {xr('ITB')[(g82 > 0) & IS].mean() * 252:+.1%}/yr, "
          f"OOS {xr('ITB')[(g82 > 0) & ~IS].mean() * 252:+.1%}/yr; off gate IS {xr('ITB')[(g82 == 0) & IS].mean() * 252:+.1%}, OOS {xr('ITB')[(g82 == 0) & ~IS].mean() * 252:+.1%}")
    for cap_ in (.05, .10):
        c_, s_ = sleeve(g82, {'ITB': xr('ITB')}, cap=cap_); e82 = run(f"82 lumber 3m < 0 -> ITB {cap_:.0%} capped", cols={'itb': (c_, s_)}, wx=[1.])
        c0, s0 = sleeve(g82, {'ITB': 0 * bill}, cap=cap_); e0 = run(f"82 CONTROL same gate, same capital, zero excess ({cap_:.0%})", cols={'itb': (c0, s0)}, wx=[1.])
        cmp('82', e82, e0, 'same-capital control')
        cu, su = sleeve(pd.Series(1., ix), {'ITB': xr('ITB')}, cap=cap_); eu = run(f"82 CONTROL ungated ITB {cap_:.0%}", cols={'itb': (cu, su)}, wx=[1.])
        cmp('82', e82, eu, 'ungated ITB')

# ---------------------------------------------------------------- 84
if '84' in SEC:
    print("\n=== 84: buyback filter, dei share count fell over the prior two filings ===")
    cikm = json.load(open('engine/.cache/backend/bb/sec_ticker_cik.json')); DEI = {}

    def dei(c):
        if c not in DEI:
            fp = f'{C_}edgar/dei_shares/{c}.parquet'
            DEI[c] = (pd.read_parquet(fp).assign(end=lambda z: pd.to_datetime(z.end)).drop_duplicates('end').sort_values('end')
                      .set_index('end')['val'].astype(float)) if os.path.exists(fp) else None
        return DEI[c]
    st84 = []
    for t_, fl in zip(E.ticker, E.filed):
        cc_ = cikm.get(t_) or cikm.get(str(t_).replace(".", "-"))
        v = dei(str(int(cc_))) if cc_ else None
        if v is None:
            st84.append('nodata'); continue
        v = v[(v.index <= fl - pd.Timedelta(days=45)) & (v > 0)]
        st84.append('short' if len(v) < 3 else ('fell' if v.iloc[-1] < v.iloc[-3] * .995 else 'flat/up'))
    E['dei'] = st84
    print("  buyback trades by share-count state: " + E.dei.value_counts().to_dict().__str__() + "; mean excess by state: "
          + E.groupby('dei').x.agg(['mean', 'count']).round(4).to_dict().__str__())
    print("  IS/OOS mean excess by state: " + E.assign(oos=E.td >= ix[~IS][0]).groupby(['oos', 'dei']).x.agg(['mean', 'count']).round(4).to_string().replace('\n', ' | '))
    excl_run("84a buyback: keep share count fell (no data kept)", ex_bb=(E.dei == 'flat/up').to_numpy())
    excl_run("84b buyback: keep share count fell only", ex_bb=(E.dei != 'fell').to_numpy())

# ---------------------------------------------------------------- 85
if '85' in SEC:
    print("\n=== 85: Reg SHO threshold list exclusion ===")
    fs = sorted(glob.glob(f'{C_}regsho/*.parquet')); RD = pd.DatetimeIndex([pd.Timestamp(os.path.basename(p)[:10]) for p in fs])
    RS = {d_: set(pd.read_parquet(p).t.astype(str)) for d_, p in zip(RD, fs)}

    def on_list(t_, day):
        kq = RD.searchsorted(day) - 1                                   # the last list published before the entry day
        return kq >= 0 and (day - RD[kq]).days <= 5 and t_ in RS[RD[kq]]
    ex_s = np.array([on_list(t_, d_) for t_, d_ in zip(TKR, DIN)]); ex_b = np.array([on_list(t_, d_) for t_, d_ in zip(E.ticker.astype(str), E.td)])
    print(f"  lists {RD.min():%Y-%m-%d}..{RD.max():%Y-%m-%d} ({len(RD)}); shares-leg entries before the first list: {(DIN < RD.min()).sum()}")
    excl_run("85 Reg SHO threshold names skipped (shares + buyback)", ex_sh=ex_s, ex_bb=ex_b)

# ---------------------------------------------------------------- 86
if '86' in SEC:
    print("\n=== 86: dividend-cut exclusion on the shares leg ===")
    CUT = {}
    for t_ in sorted(set(TKR)):
        fs = sorted(glob.glob(f'{C_}dividends/{t_}_*.parquet'))
        if not fs:
            CUT[t_] = None; continue
        dv = pd.read_parquet(fs[-1]); dv['ex'] = pd.to_datetime(dv.ex_dividend_date); dv = dv.sort_values('ex').drop_duplicates('ex')
        pa = dv.cash_amount.shift(1); gap = dv.ex.diff().dt.days
        CUT[t_] = dv.ex[(dv.cash_amount < .9 * pa) & (gap < 200)].tolist()
    ex6 = np.array([bool(CUT.get(t_)) and any(0 < (d_ - c).days <= 60 for c in CUT[t_]) for t_, d_ in zip(TKR, DIN)])
    print(f"  tickers with dividend files {sum(v is not None for v in CUT.values())} of {len(CUT)}; with a cut {sum(bool(v) for v in CUT.values())}")
    excl_run("86 shares-leg entries within 60 days after a dividend cut skipped", ex_sh=ex6)

# ---------------------------------------------------------------- breadth (88, 89)
if SEC & {'88', '89'}:
    fs = [p for p in sorted(glob.glob(f'{C_}grouped/*.parquet')) if os.path.basename(p)[:10] >= '2018-06-01']
    GL = pd.concat([pd.read_parquet(p, columns=['ticker', 'close', 'volume']).assign(date=pd.Timestamp(os.path.basename(p)[:10])) for p in fs])
    GL = GL[GL.close > 0]
    CL = GL.pivot_table(index='date', columns='ticker', values='close', aggfunc='last').sort_index()
    VO = GL.pivot_table(index='date', columns='ticker', values='volume', aggfunc='last').reindex(CL.index)
    CL = CL[CL.notna().sum(1) > 3000]; VO = VO.reindex(CL.index)
    liq = (CL.shift(1) > 5) & (VO.shift(1) > 1e5)
    R1 = CL / CL.shift(1) - 1
    BR = ((R1 < -.10) & liq).sum(1) / liq.sum(1)
    LO = CL.rolling(252, min_periods=200).min(); NL = ((CL <= LO) & liq & LO.notna()).sum(1) / (liq & LO.notna()).sum(1)
    print(f"\nbreadth: {len(CL)} days {CL.index.min():%Y-%m-%d}..{CL.index.max():%Y-%m-%d}; liquid names median {int(liq.sum(1).median())}; "
          f"down > 10% share 99th pct {BR.quantile(.99):.2%}; new-low share 95th pct {NL.quantile(.95):.1%}")

if '88' in SEC:
    print("\n=== 88: crash-breadth washout clears the VIX/VIX3M gate early ===")
    for q_ in (.99, .98):
        thr = BR[BR.index < ix[~IS][0]].quantile(q_); wo = (BR > thr)
        print(f"  washout days (share > {thr:.2%}, IS {q_:.0%} quantile): {int(wo.sum())}: " + ", ".join(f"{a:%Y-%m-%d}" for a in wo[wo].index[:40]))
        w10 = latch(pv(wo.astype(float)) > 0, 10)
        g88 = VG & ~w10
        print(f"  gate days cleared early: {int((VG & w10).sum())} of {int(VG.sum())}")
        e = run(f"88 VIX/VIX3M gate, cleared 10 sessions after a washout (q {q_:.0%})", gO(g88)); cmp('88', e, E41, '41 VIX/VIX3M gate')

if '89' in SEC:
    print("\n=== 89: new 52-week-low spike -> shares-leg entries x1.5 ===")
    for thr in (.10, .20):
        spd = NL[NL > thr].index
        nxt = np.array([((spd < d_) & (spd >= d_ - pd.Timedelta(days=8))).any() for d_ in DIN])
        mult = np.where(nxt, 1.5, 1.)
        print(f"  spike days (new-low share > {thr:.0%}): {len(spd)} ({', '.join(sorted(set(f'{a:%Y-%m}' for a in spd)))}); taken trades sized up {int((nxt & k20).sum())} "
              f"(2020-03: {int((nxt & k20 & (DIN.dt.strftime('%Y-%m') == '2020-03').to_numpy()).sum())}); their mean r {TT_.r[nxt & k20].mean():+.2%}")
        o89, a89 = shares_oa(k20, mult)
        e = run(f"89 new-low share > {thr:.0%}: next-5-session entries x1.5", Om2={'shares': o89}, Am2={'shares': a89})
        m2 = mult.copy(); m2[(DIN.dt.strftime('%Y-%m') == '2020-03').to_numpy()] = 1.
        o89b, a89b = shares_oa(k20, m2)
        run(f"89 same without the 2020-03 size-ups", Om2={'shares': o89b}, Am2={'shares': a89b})

# ---------------------------------------------------------------- 90
if '90' in SEC:
    print("\n=== 90: MSTR / COIN borrow fee jump -> ungated BTC sleeve x0.5 ===")
    BD = pd.read_parquet(f'{C_}iborrowdesk/usa.parquet', columns=['date', 'fee', 'ticker'], filters=[('ticker', 'in', ['MSTR', 'COIN'])])
    BD['date'] = pd.to_datetime(BD.date)
    jm = None
    for t_ in ('MSTR', 'COIN'):
        fe = BD[BD.ticker == t_].groupby('date').fee.last().sort_index(); j_ = fe > 2 * fe.rolling(20, min_periods=10).median().shift(1)
        print(f"  {t_}: fee days {len(fe)}, jump days {int(j_.sum())}, in sample {int(j_[j_.index >= ix[0]].sum())}")
        jm = j_ if jm is None else jm.reindex(jm.index.union(j_.index)).fillna(False) | j_.reindex(jm.index.union(j_.index)).fillna(False)
    g90 = latch(pv(jm.astype(float)) > 0, 10)
    print(f"  trim on {g90.mean():.0%} of sessions, {trades(g90)} episodes; BTC ungated sleeve per-$1 on trim days IS {B['btc sleeve'][g90 & IS].sum():+.1%} OOS {B['btc sleeve'][g90 & ~IS].sum():+.1%}")
    run("90 borrow-fee jump -> btc sleeve x0.5 (10 sessions)", {'btc sleeve': pd.Series(np.where(g90, .5, 1.), ix)})

# ---------------------------------------------------------------- 91
if '91' in SEC:
    print("\n=== 91: 10- / 30-year auction tail proxy -> overlays x0.5 next session ===")
    AU = pd.read_parquet(f'{C_}treasury/auctions_10_30.parquet')
    AU = AU[AU.originalSecurityTerm.isin(['10-Year', '30-Year']) & ~AU.securityType.str.contains('TIPS|FRN', na=False)
            & ~AU.get('inflationIndexSecurity', pd.Series('No', AU.index)).eq('Yes') & (AU.highYield.astype(str).str.len() > 0)].copy()
    AU['day'] = pd.to_datetime(AU.competitiveAuctionCloseDate.str[:10]); AU['hy'] = pd.to_numeric(AU.highYield, errors='coerce')
    AU = AU.dropna(subset=['hy']).sort_values('day')
    cmx = {"10-Year": fz("DGS10")}
    try:
        cmx["30-Year"] = fz("DGS30")
    except Exception:
        print("  DGS30 not on disk: 30-year auctions use DGS10 + the prior-day 30y-10y gap is unknown -> 10-year only")
    AU = AU[AU.originalSecurityTerm.isin(list(cmx))]
    AU['cmt'] = [cmx[t_].reindex([d_]).iloc[0] if d_ in cmx[t_].index else np.nan for t_, d_ in zip(AU.originalSecurityTerm, AU.day)]
    AU['tl'] = (AU.hy - AU.cmt) * 100
    AU = AU[AU.day >= ix[0] - pd.Timedelta(days=30)]
    print(f"  auctions {len(AU)} ({AU.originalSecurityTerm.value_counts().to_dict()}); tail proxy bp: median {AU.tl.median():+.1f}, "
          f"> 2 bp {int((AU.tl > 2).sum())}; QQQ next-day return after tail > 2 bp {r_('QQQ').shift(-1).reindex(AU.day[AU.tl > 2]).mean():+.2%} "
          f"vs other auctions {r_('QQQ').shift(-1).reindex(AU.day[AU.tl <= 2]).mean():+.2%}")
    tl = pd.Series(False, ix)
    for d_ in AU.day[AU.tl > 2]:
        kq = ix.searchsorted(d_, side="right")
        if kq < len(ix): tl.iloc[kq] = True
    e = run("91 auction tail proxy > 2 bp -> overlays x0.5 next session", gO(tl)); cmp('91', e, E41, '41 VIX/VIX3M gate')

# ---------------------------------------------------------------- 92
if '92' in SEC:
    print("\n=== 92: repo stress, SOFR - IORB > 5 bp -> overlays x0.5 ===")
    sofr = fz('SOFR'); pol = fz('IORB').combine_first(fz('IOER')).sort_index()
    sp_ = (sofr - pol.reindex(sofr.index.union(pol.index)).ffill().reindex(sofr.index)).dropna()
    ev5 = sp_[sp_ > .05]; ins = ev5[ev5.index >= ix[0]]
    print(f"  SOFR - IORB/IOER > 5 bp: {len(ev5)} days since {sp_.index.min():%Y-%m}, {len(ins)} in sample: " + ", ".join(f"{a:%Y-%m-%d} {100 * v:+.0f}" for a, v in ins.items()))
    g92 = pv((sp_ > .05).astype(float)) > 0
    if g92.sum() >= 5:
        e = run("92 SOFR - IORB > 5 bp -> overlays x0.5", gO(g92)); cmp('92', e, E41, '41 VIX/VIX3M gate')
        for th_ in (.10, .15):   # stricter repo-stress thresholds
            g_ = pv((sp_ > th_).astype(float)) > 0
            print(f"  > {th_ * 100:.0f} bp: {int(g_.sum())} sessions, {int((g_ & ~g_.shift(1, fill_value=False)).sum())} episodes")
            run(f"92 SOFR - IORB > {th_ * 100:.0f} bp -> overlays x0.5", gO(g_))
        run("92 SOFR - IORB > 5 bp, without the 2020-03 days", gO(g92 & (ix >= '2020-06-01')))
    else:
        print(f"  {int(g92.sum())} sessions < 5 events: killed on its own line")

# ---------------------------------------------------------------- 95
if '95' in SEC:
    print("\n=== 95: Wikipedia Bitcoin pageviews top decile -> ungated BTC sleeve x0.5 ===")
    bv = views('Bitcoin').rolling(7).sum(); top = bv > bv.rolling(365, min_periods=200).quantile(.9)
    g95 = pv(top.astype(float)) > 0
    print(f"  trim on {g95.mean():.0%} of sessions, {trades(g95)} episodes; ungated BTC per-$1 on trim days IS {B['btc sleeve'][g95 & IS].sum():+.1%} "
          f"OOS {B['btc sleeve'][g95 & ~IS].sum():+.1%}; off trim IS {B['btc sleeve'][~g95 & IS].sum():+.1%} OOS {B['btc sleeve'][~g95 & ~IS].sum():+.1%}")
    run("95 Bitcoin pageviews top decile -> btc sleeve x0.5", {'btc sleeve': pd.Series(np.where(g95, .5, 1.), ix)})
    run("95b same, all three BTC legs x0.5", {k: pd.Series(np.where(g95, .5, 1.), ix) for k in BL})

# ---------------------------------------------------------------- 96
if '96' in SEC:
    print("\n=== 96: Wikipedia 'Stock market crash' pageview spike -> overlays x0.5 ===")
    cv = views('Stock_market_crash').rolling(7).sum(); spc = cv > 3 * cv.rolling(365, min_periods=200).median()
    g96 = pv(spc.astype(float)) > 0
    print(f"  spike on {g96.mean():.0%} of sessions ({trades(g96)} episodes): " + ", ".join(f"{a:%Y-%m-%d}..{b:%Y-%m-%d}" for a, b in eps_of(g96))
          + f"; overlap with VIX/VIX3M gate {(g96 & VG).sum()} of {g96.sum()}")
    e = run("96a crash pageview spike alone -> overlays x0.5", gO(g96)); cmp('96a', e, E41, '41 VIX/VIX3M gate')
    e = run("96b crash pageview spike OR VIX/VIX3M -> overlays x0.5", gO(g96 | VG)); cmp('96b', e, E41, '41 VIX/VIX3M gate')

# ---------------------------------------------------------------- 100
if '100' in SEC:
    print("\n=== 100: real-yield gate on a GLD 10% sleeve ===")
    dfi = fz('DFII10'); g100 = pv((dfi - dfi.shift(63) <= 0).astype(float))
    yr = ix.year
    print(f"  gate on {g100.mean():.0%} of sessions, {trades(g100)} entries; GLD excess per-$1 summed by year, gated / ungated: "
          + ", ".join(f"{y_} {(gld * g100)[yr == y_].sum():+.0%}/{gld[yr == y_].sum():+.0%}" for y_ in sorted(set(yr))))
    cg, sg = sleeve(g100, {'GLD': gld}, cap=.10); eg = run("100 GLD 10% while DFII10 63-session change <= 0 (capped)", cols={'gld': (cg, sg)}, wx=[1.])
    cu, su = sleeve(pd.Series(1., ix), {'GLD': gld}, cap=.10); eu = run("100 CONTROL ungated GLD 10% (capped)", cols={'gld': (cu, su)}, wx=[1.])
    cmp('100', eg, eu, 'ungated GLD 10%')
