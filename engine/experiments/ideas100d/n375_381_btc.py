"""Global ideas 375-381 (BTC sleeves, engine/reports/new_ideas_2026-12-27.md), 2026-12-27. Harness dh.py (main weights w0 on the
rerun live stack, baseline 60.3 / 2.66 / -12.4). The BTC legs are engine/.cache/btc_legs.parquet (B): calendar-day UTC signals,
position shifted 2 calendar days, compounded onto US sessions, 30 bp per change. A BTC-side gate g (calendar day, known at the UTC
close) is applied as the legs are: shifted 2 calendar days, then onto US sessions (ffill), and scales the per-$1 US-session stream.
  375 ungated sleeve x0.5 while BTC > 2.0 x its 200-day average, back at < 1.6 x (+ neighbours, + both sleeves)
  376 gated sleeve x4/3 (18 -> 24 in the idea's units) while 30-day USDT supply growth > 5%; control 20 circular shifts
  377 capitulation DCA entered in three tranches (1/3 now, 1/3 after 5 sessions, 1/3 after 10), rebuilt from NUPL
  378 QQQ 200-day gate for the gated sleeve switches only after 2 consecutive closes in the new state
  379 drift band: IBIT holding resized only when > 20% off target (5 bp per IBIT trade) vs daily resizing at 5 bp
  380 BTC legs in IBIT hours: position decided at 15:50 ET, BTC at 16:00 ET (eod5m BTC-USD) close to close
  381 ungated sleeve via a 0.80-delta ~1-year IBIT call (Black-Scholes proxy, IV of the longest listed expiry), rolled at 60 DTE"""
exec(open('engine/experiments/ideas100d/dh.py').read())
exec(open('engine/experiments/ideas100b/xh.py').read())
cal = pd.date_range('2017-09-01', ix[-1], freq='D')
bc = btc.reindex(cal).ffill(); rc = bc.pct_change().fillna(0)
on_us = lambda x: (1 + x).cumprod().reindex(ix, method='ffill').pct_change().fillna(0)
to_us = lambda g: g.reindex(cal).ffill().shift(2).reindex(ix, method='ffill')


def per_ep(flag, e, b=None, pad=20):
    b = EB if b is None else b; x = e - b; out = []
    for s in episodes(flag):
        a, z = [pd.Timestamp(t) for t in s.split('..')]; j = min(ix.searchsorted(z) + pad, len(ix) - 1)
        out.append(f"{s} ({int(flag[a:z].sum())} d) {x[a:ix[j]].sum() * 100:+.2f}%")
    print("    per episode (diff in % of equity, through 20 sessions after): " + "; ".join(out))


# ---------------------------------------------------------------- 375
print("\n=== 375: froth trim on the ungated BTC sleeve ===")
ratio = bc / bc.rolling(200).mean()
def hyst(on, off):
    st, out = False, []
    for v in ratio.to_numpy():
        st = (v > on) if not st else not (v < off); out.append(st)
    return pd.Series(out, cal)
for on, off, legs in ((2.0, 1.6, ['btc sleeve']), (1.8, 1.4, ['btc sleeve']), (2.2, 1.8, ['btc sleeve']),
                      (2.0, 1.6, ['btc sleeve', 'btc sleeve gated'])):
    fl = to_us(hyst(on, off)).fillna(False).astype(bool); act = fl & (B['pos btc sleeve'] > 0)
    print(f"  trim {on}/{off} on {', '.join(legs)}: flag on {fl.sum()} sessions, sleeve active and trimmed {act.sum()} ({act[~IS].sum()} OOS); "
          f"episodes {episodes(fl)}")
    e = run(f"375 trim {on}/{off} x0.5 {'+'.join(legs)}", {k: pd.Series(np.where(fl, .5, 1.), ix) for k in legs})
    per_ep(fl, e)

# ---------------------------------------------------------------- 376
print("\n=== 376: gated sleeve x4/3 while 30-day USDT supply growth > 5% ===")
us = pd.read_parquet('engine/.cache/onchain_btc/cm_usdt.parquet').CapMrktCurUSD; us.index = pd.to_datetime(us.index).tz_localize(None)
gr = us.reindex(cal).ffill().pct_change(30)
for th in (.05, .03, .08):
    fl = to_us(gr > th).fillna(False).astype(bool); act = fl & (B['pos btc sleeve gated'] > 0)
    print(f"  growth > {th:.0%}: on {fl.mean():.0%} of sessions, active and sized up {act.sum()} ({act[~IS].sum()} OOS), {len(episodes(fl))} episodes")
    g = pd.Series(np.where(fl, 4 / 3, 1.), ix)
    e = run(f"376 USDT growth > {th:.0%}: gated sleeve x4/3", {'btc sleeve gated': g})
    if th == .05:
        Om, Am = scaled({'btc sleeve gated': g}); print(f"    max overlay use {(A0.assign(**Am).to_numpy() @ w0).max():.0%}")
        rng = np.random.default_rng(0); D = []
        for s in range(20):
            k = int(rng.integers(100, len(ix) - 100)); gs = pd.Series(np.roll(g.to_numpy(), k), ix)
            Om, Am = scaled({'btc sleeve gated': gs}); O_, A_ = O0.copy(), A0.copy()
            for c in Om: O_[c] = Om[c]; A_[c] = Am[c]
            es = pd.Series(O_.to_numpy() @ w0 + np.clip(1 - A_.to_numpy() @ w0, 0, 1) * G0.to_numpy()
                           - np.abs(np.diff(np.clip(1 - A_.to_numpy() @ w0, 0, 1), prepend=np.clip(1 - A_.to_numpy() @ w0, 0, 1)[0])) * 2e-4, ix)
            D.append(((es - EB)[IS].sum(), (es - EB)[~IS].sum()))
        D = np.array(D); x = e - EB
        print(f"    random-timing control (20 circular shifts): IS diff sum median {np.median(D[:, 0]) * 100:+.2f}% (rule {x[IS].sum() * 100:+.2f}%, "
              f"rule beats {(D[:, 0] < x[IS].sum()).mean():.0%}), OOS median {np.median(D[:, 1]) * 100:+.2f}% (rule {x[~IS].sum() * 100:+.2f}%, "
              f"beats {(D[:, 1] < x[~IS].sum()).mean():.0%})")

# ---------------------------------------------------------------- 377
print("\n=== 377: capitulation sleeve in three tranches ===")
cm = pd.read_parquet('engine/.cache/onchain_btc/cm_btc.parquet'); cm.index = pd.to_datetime(cm.index).tz_localize(None)
NU = (1 - 1 / pd.to_numeric(cm.CapMVRVCur, errors='coerce')).reindex(cal).ffill()
cur, dca = 0., []
for t, nu in zip(cal, NU.to_numpy()):
    if nu > .6: cur = 0.
    elif nu < 0 and t.day_of_week == 0: cur = min(1., cur + 1 / 52)
    dca.append(cur)
dca = pd.Series(dca, cal)
tr = ((dca + dca.shift(7).fillna(0) + dca.shift(14).fillna(0)) / 3).where(dca > 0, 0.)
def leg(sig, c=3e-3):
    p = sig.shift(2).fillna(0); return on_us(p * rc - p.diff().abs().fillna(0) * c), p.reindex(ix, method='ffill').fillna(0)
L0, p0 = leg(dca); L3, p3 = leg(tr)
print(f"  rebuilt DCA leg vs btc_legs.parquet: corr {L0.corr(B['btc capitulation']):.3f}, position match {(p0 - B['pos btc capitulation']).abs().max():.3f}")
print(f"  NUPL < 0 runs (calendar): {episodes(NU < 0)}")
base377 = run("377 control: rebuilt DCA (1/52 weekly)", Om2={'btc capitulation': L0 - p0 * bill}, Am2={'btc capitulation': p0})
e = run("377 three tranches of each weekly buy (0 / 5 / 10 sessions)", Om2={'btc capitulation': L3 - p3 * bill}, Am2={'btc capitulation': p3})
dsum("377 tranches vs rebuilt DCA", e, base377)
fl = p0 > 0; per_ep(fl, e, base377)
# lump entry: 1/2 position at once at the first NUPL<0 Monday of an episode, vs the same in three tranches
lump = (dca > 0).astype(float) * .5
lt = ((lump + lump.shift(7).fillna(0) + lump.shift(14).fillna(0)) / 3).where(lump > 0, 0.)
Ll, pl = leg(lump); Lt, pt = leg(lt)
el = run("377b lump entry 50% at the trigger (no DCA)", Om2={'btc capitulation': Ll - pl * bill}, Am2={'btc capitulation': pl})
et = run("377b lump entry in three tranches", Om2={'btc capitulation': Lt - pt * bill}, Am2={'btc capitulation': pt})
dsum("377b tranches vs lump", et, el); per_ep(pl > 0, et, el)

# ---------------------------------------------------------------- 378
print("\n=== 378: QQQ 200-day gate confirmed by 2 consecutive closes ===")
Q = P.px('QQQ'); Q.index = pd.to_datetime(Q.index); gq = (Q > Q.rolling(200).mean())
def confirm(s, n=2):
    st, out, run_ = bool(s.iloc[0]), [], 0
    for v in s.to_numpy():
        run_ = run_ + 1 if v != st else 0
        if run_ >= n: st, run_ = v, 0
        out.append(st)
    return pd.Series(out, s.index)
gc = confirm(gq)
h0 = to_us(gq).fillna(0).astype(float); h2 = to_us(gc).fillna(0).astype(float)
pu, pg = B['pos btc sleeve'], B['pos btc sleeve gated']
print(f"  plain gate rebuild matches pos gated on {((h0 * pu - pg).abs() < 1e-9).mean():.1%} of sessions; QQQ gate flips {int(gq.astype(int).diff().abs().sum())} "
      f"-> confirmed {int(gc.astype(int).diff().abs().sum())}; flips while the sleeve is on: plain {int((h0.diff().abs() * (pu > 0)).sum())}, "
      f"confirmed {int((h2.diff().abs() * (pu > 0)).sum())}")
mk = lambda h: (h * B['btc sleeve'] - h * pu * bill - h.diff().abs().fillna(0) * pu * 3e-3, h * pu)
o0, a0 = mk(h0); o2, a2 = mk(h2)
c378 = run("378 control: plain gate rebuilt", Om2={'btc sleeve gated': o0}, Am2={'btc sleeve gated': a0})
e = run("378 gate confirmed by 2 closes", Om2={'btc sleeve gated': o2}, Am2={'btc sleeve gated': a2})
dsum("378 vs plain gate rebuilt", e, c378)
o3, a3 = mk(to_us(confirm(gq, 3)).fillna(0).astype(float)); e3 = run("378 gate confirmed by 3 closes", Om2={'btc sleeve gated': o3}, Am2={'btc sleeve gated': a3})
dsum("378 3 closes vs plain gate rebuilt", e3, c378)

# ---------------------------------------------------------------- 379
print("\n=== 379: drift band for the BTC legs (IBIT holding, 5 bp per IBIT trade) ===")
rus = on_us(rc)
GAP = ((pd.Series(ix, ix) - pd.Series(ix, ix).shift(1)).dt.days > 1).to_numpy()   # after a weekend / holiday the US-session return spans
# calendar days whose signal came after the prior session: use the prior session's position (no look-ahead; B itself changes mid-gap)
for k in BL:
    print(f"  {k}: US-session BTC return rebuild vs leg / position: corr {(B[k] / B['pos ' + k]).where(B['pos ' + k] > 0).corr(rus.where(B['pos ' + k] > 0)):.3f}")
def drift(k, band, c=5e-4):
    pb = B['pos ' + k]; T = pd.Series(np.where(GAP, pb.shift(1), pb), ix).fillna(0).to_numpy(); r = rus.to_numpy(); h = np.zeros(len(T)); hl = 0.; ret = np.zeros(len(T)); cost = np.zeros(len(T)); n = 0
    for i in range(len(T)):
        if i > 0:
            ret[i] = hl * r[i]; hl = hl * (1 + r[i]) / (1 + hl * r[i]) if hl > 0 else 0.
        tg = T[i + 1] if i + 1 < len(T) else T[i]
        chg = tg != (T[i])
        if chg: cost[i] += abs(tg - hl) * 3e-3; hl = tg; n += 1      # target change: as the backtest, 30 bp
        elif tg > 0 and (band is None or abs(hl / tg - 1) > band):
            if abs(tg - hl) > 1e-12: cost[i] += abs(tg - hl) * c; n += 1
            hl = tg
        h[i] = hl
    hs = pd.Series(h, ix).shift(1).fillna(0)
    return pd.Series(ret - cost, ix), hs, n
OM, AM = {}, {}
for band, cc in ((None, 0.), (None, 5e-4), (.2, 5e-4), (.1, 5e-4)):
    Om, Am = {}, {}; ns = []
    for k in BL:
        l, hs, n = drift(k, band, cc); Om[k] = l - hs * bill; Am[k] = hs; ns.append(n)
    tag = ('daily resize' if band is None else f'band {band:.0%}') + (' FREE' if cc == 0 else '')
    if cc == 0:
        OM['free'] = run(f"379 {tag} (backtest assumption; same position timing)", Om2=Om, Am2=Am); continue
    e = run(f"379 {tag}, 5 bp per IBIT trade", Om2=Om, Am2=Am); print(f"    IBIT trades per leg {dict(zip(BL, ns))}")
    OM[band] = e
dsum("379 daily resize 5 bp vs free resize", OM[None], OM['free'])
dsum("379 band 20% vs free resize", OM[.2], OM['free'])
dsum("379 band 20% vs daily resize (both 5 bp)", OM[.2], OM[None])
dsum("379 band 10% vs daily resize (both 5 bp)", OM[.1], OM[None])

# ---------------------------------------------------------------- 380
print("\n=== 380: BTC legs in IBIT hours (15:50 decision, BTC 16:00 ET close to close) ===")
b5 = pd.read_parquet('engine/.cache/eod5m/BTC-USD.parquet').close; b5.index = b5.index.tz_convert('America/New_York')
b5 = b5[~b5.index.duplicated()].sort_index()
ts = pd.DatetimeIndex([pd.Timestamp(d).tz_localize('America/New_York') + pd.Timedelta(hours=15, minutes=55) for d in ix])
p16 = pd.Series(b5.asof(ts).to_numpy(), ix)                       # last 5-minute close at or before the 15:55-16:00 bar
lag16 = pd.Series([(t - b5.index[b5.index.searchsorted(t, 'right') - 1]).total_seconds() / 60 for t in ts], ix)
r16 = p16.pct_change().fillna(0)
print(f"  BTC 16:00 ET price (as of 15:55 bar): stale > 30 min on {(lag16 > 30).mean():.1%} of sessions; corr of 16:00-ET session "
      f"return with the UTC-close session return {r16.corr(on_us(rc)):.3f}; by year stale share "
      + ", ".join(f"{y} {(lag16[ix.year == y] > 30).mean():.0%}" for y in sorted(set(ix.year))))
prev = pd.Series(ix, ix).shift(1)
gap = ((pd.Series(ix, ix) - prev).dt.days > 1).to_numpy()
Om, Am = {}, {}
for k in BL:
    pb = B['pos ' + k]; p16k = pd.Series(np.where(gap, pb.shift(1), pb), ix).fillna(0)   # after a weekend / holiday: prior session's position
    for c, tag in ((3e-3, '30 bp'),):
        l = p16k * r16 - p16k.diff().abs().fillna(0) * c
        Om[k] = l - p16k * bill; Am[k] = p16k
        print(f"  {k}: leg alone Sharpe base {sh(B[k] - B['pos ' + k] * bill):.2f} -> IBIT hours {sh(l - p16k * bill):.2f}; "
              f"leg CAGR {cagr(B[k]):.1%} -> {cagr(l):.1%}")
Omc = {k: Am[k] * rus - Am[k].diff().abs().fillna(0) * 3e-3 - Am[k] * bill for k in BL}
c380 = run("380 control: same positions, BTC at the UTC close (30 bp)", Om2=Omc, Am2=Am)
e380 = run("380 all three BTC legs in IBIT hours, 30 bp per change", Om2=Om, Am2=Am)
dsum("380 IBIT hours vs same positions at the UTC close", e380, c380)
rIB = ICL.reindex(ix).pct_change()
mI = rIB.notna() & (ix >= pd.Timestamp('2024-01-12'))
print(f"  IBIT close-to-close vs BTC 16:00 ET (eod5m) session returns, {mI.sum()} sessions: corr {rIB[mI].corr(r16[mI]):.3f}, "
      f"sum IBIT {rIB[mI].sum():+.1%} vs BTC 16:00 {r16[mI].sum():+.1%} vs BTC UTC close {rus[mI].sum():+.1%}")
r16i = r16.where(~mI, rIB)
OmI = {k: Am[k] * r16i - Am[k].diff().abs().fillna(0) * 3e-3 - Am[k] * bill for k in BL}
eI = run("380 IBIT hours, actual IBIT closes from 2024-01-12 (30 bp)", Om2=OmI, Am2=Am)
dsum("380 IBIT closes vs same positions at the UTC close", eI, c380)
for k in BL:
    print(f"  {k} OOS leg CAGR: UTC close {cagr(Omc[k][~IS] + bill[~IS]):.1%}, BTC 16:00 {cagr(Om[k][~IS] + bill[~IS]):.1%}, IBIT closes {cagr(OmI[k][~IS] + bill[~IS]):.1%}")
Om5 = {k: Am[k] * r16 - Am[k].diff().abs().fillna(0) * 5e-4 - Am[k] * bill for k in BL}
run("380 IBIT hours, 5 bp per change", Om2=Om5, Am2=Am)

# ---------------------------------------------------------------- 381
print("\n=== 381: ungated sleeve via a 0.80-delta ~1-year IBIT call (Black-Scholes proxy) ===")
ch = P.load('IBIT', 'chain_1550'); ch = ch[ch.right == 'C'].copy()
ch['date'] = pd.to_datetime(ch.date).dt.normalize(); ch['expiration'] = pd.to_datetime(ch.expiration).dt.normalize()
ch['dte'] = (ch.expiration - ch.date).dt.days; ch['S'] = ICL.reindex(ch.date).values; ch['mid'] = (ch.bid + ch.ask) / 2
ch = ch[(ch.bid > 0) & ch.S.notna()]
lx = ch[ch.dte == ch.groupby('date').dte.transform('max')].copy()
lx = lx[(lx.strike < lx.S) & (lx.strike > .6 * lx.S)]
Tq = lx.dte.values / 365; rq = P.TB.reindex(lx.date, method='ffill').fillna(0).values * 252
lo, hi = np.full(len(lx), 1e-3), np.full(len(lx), 4.)
for _ in range(40):
    m_ = (lo + hi) / 2; fz = _bsc(lx.S.values, lx.strike.values, Tq, m_, rq) - lx.mid.values
    hi = np.where(fz > 0, m_, hi); lo = np.where(fz > 0, lo, m_)
lx['iv'] = (lo + hi) / 2; lx['delta'] = P.bsp(lx.S.values, lx.strike.values, Tq, lx.iv.values, rq)[1] + 1
lx = lx[(lx.iv > .1) & (lx.iv < 2) & (lx.delta > .6) & (lx.delta < .95)]
lx = lx.reset_index(drop=True); lx['dd'] = (lx.delta - .8).abs(); pick = lx.loc[lx.groupby('date').dd.idxmin()].set_index('date')
pick = pick[~pick.index.duplicated()]; pick['rsp'] = (pick.ask - pick.bid) / pick.mid
print(f"  proxy IV (longest listed expiry, ~0.80 delta): {len(pick)} days {pick.index.min().date()}..{pick.index.max().date()}, "
      f"median IV {pick.iv.median():.0%}, median DTE {pick.dte.median():.0f}, median spread {pick.rsp.median():.1%} of mid")
iv = pick.iv.reindex(ix).ffill(); sp = pick.rsp.reindex(ix).ffill()
W8 = ix[(ix >= pick.index.min()) & iv.notna().to_numpy()]
S_ = ICL.reindex(ix).ffill(); rI = S_.pct_change().fillna(0); TBa = P.TB.reindex(ix, method='ffill').fillna(0) * 252
pu = B['pos btc sleeve']; pI = pd.Series(np.where(gap, pu.shift(1), pu), ix).fillna(0)
from statistics import NormalDist as _ND
_N = type('N', (), {'ppf': staticmethod(lambda x: _ND().inv_cdf(x))})
def kfor(S, T, v, r, d=.8):
    return S * np.exp(-(_N.ppf(d) * v * np.sqrt(T) - (r + v * v / 2) * T))
pnl = pd.Series(0., ix); cap = pd.Series(0., ix); n_, K_, Te, cost = 0., 0., None, pd.Series(0., ix); ntr = 0; extr = []
for i, d in enumerate(W8):
    S, v, r0 = S_[d], iv[d], TBa[d]
    if n_ > 0:
        T = max((Te - d).days, 1) / 365; C = _bsc(S, K_, T, v, r0); pnl[d] = n_ * (C - Cp); Cp = C
    tgt = pI.shift(-1).get(d, pI[d]) if d != W8[-1] else pI[d]
    roll = n_ > 0 and (Te - d).days <= 60
    if tgt <= 0 and n_ > 0:
        cost[d] += n_ * Cp * sp[d] / 2; n_ = 0; ntr += 1
    elif tgt > 0 and (n_ == 0 or roll or abs(n_ * P.bsp(S, K_, max((Te - d).days, 1) / 365, v, r0)[1] * S + n_ * 0 - tgt) / tgt > .25 and False):
        if n_ > 0: cost[d] += n_ * Cp * sp[d] / 2
        Te = d + pd.Timedelta(days=365); K_ = kfor(S, 1., v, r0); Cp = _bsc(S, K_, 1., v, r0); dl = P.bsp(S, K_, 1., v, r0)[1] + 1
        n_ = tgt / (dl * S); cost[d] += n_ * Cp * sp[d] / 2; ntr += 1; extr.append((Cp - max(S - K_, 0)) / S)
    elif tgt > 0 and n_ > 0 and abs(tgt - pI[d]) > 1e-9:          # target size change (2/3 <-> 1): scale the call count
        dl = P.bsp(S, K_, max((Te - d).days, 1) / 365, v, r0)[1] + 1; n2 = tgt / (dl * S); cost[d] += abs(n2 - n_) * Cp * sp[d] / 2; n_ = n2; ntr += 1
    cap[d] = n_ * Cp if n_ > 0 else 0.
capl = cap.shift(1).fillna(0)
oc = (pnl - cost) - capl * bill
osh_ = pI * rI - pI.diff().abs().fillna(0) * 5e-4 - pI * bill
print(f"  call trades {ntr}; extrinsic at entry median {np.median(extr):.1%} of spot; capital in calls on active days median "
      f"{capl[pI > 0].median():.0%} of the leg's $1 (shares: {pI[pI > 0].median():.0%})")
m8 = ix.isin(W8)
def wst(lbl, e):
    x = e[m8]; t = x.drop(x.nlargest(10).index)
    print(f"  {lbl:52s} {cagr(x + bill[m8]):6.1%} {sh(x):5.2f} {mdd(x + bill[m8]):6.1%} | ex own top-10 {cagr(t + bill[m8].drop(x.nlargest(10).index)):6.1%} {sh(t):5.2f}")
    return x
print(f"  window {W8[0].date()}..{W8[-1].date()} ({len(W8)} sessions): main CAGR / Sharpe / DD")
wst("baseline main", EB)
es = run("381 control: ungated sleeve as IBIT shares (IBIT hours, 5 bp)", Om2={'btc sleeve': osh_.where(m8, O0['btc sleeve'])}, Am2={'btc sleeve': pI.where(m8, A0['btc sleeve'])}); xs = wst("  control in window", es)
ec = run("381 ungated sleeve as 0.80-delta 1y IBIT call (proxy)", Om2={'btc sleeve': oc.where(m8, O0['btc sleeve'])}, Am2={'btc sleeve': capl.where(m8, A0['btc sleeve'])})
xc = wst("  call in window", ec)
d = xc - xs; print(f"  call - shares in window: sum {d.sum() * 100:+.2f}%, without its 10 best days {d.drop(d.nlargest(10).index).sum() * 100:+.2f}%, "
                   f"halves {d[:len(d) // 2].sum() * 100:+.2f}% / {d[len(d) // 2:].sum() * 100:+.2f}%")
