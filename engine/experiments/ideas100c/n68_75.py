"""Ideas 68-75 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26, on the main strategy (bh.py harness: rerun live stack, main
weights w0, no leverage; n41_52_alloc.py helpers run() / scaled(); new legs take capital from the stack).
CALM sleeve reference (idea 45 made margin-free): CALM while the BLS egg price 3-month change > +20% (month + 45 days lag),
size min(12%, 1 - overlays' use that day), so peak use stays <= 100%; 10 bp per unit change of the size.
  68 CALM exit when the egg price 1-month change turns negative: (a) gate AND 1m >= 0; (b) latch: enter on 3m > 20%, hold
     until the first negative 1-month print.
  69 CALM through the ex-dividend date vs exit the close before and re-enter at the ex-day close (pre-tax and after-tax).
  70 BTC capitulation leg: exit when DVOL (prior day) < its 90-day median, vs the NUPL latch (live).
  71 RSI(2) sleeve: 3 most oversold top-50 (point-in-time) names vs QQQ alone, RSI(2) < 10 above SMA200, exit close > SMA5.
  72 noise band (long side, hourly, 0.3 bp a side, skip day after big move) on SPY and IWM as well as QQQ.
  73 RSI(2) dip buy on IBIT (BTC before 2024) while BTC > its 200-day average.
  74 VITL as half the CALM sleeve.
  75 buyback 12% per-name cap: overflow to the next-ranked authorization (sz < 5% or mcap < $1B) on the same day.
  deck-stack exec backend -- timeout 3600 env PYTHONPATH=/app python -W ignore engine/experiments/ideas100c/n68_75.py"""
import glob
src = open('engine/experiments/ideas100c/n41_52_alloc.py').read()
exec(src[:src.index("# ---------------------------------------------------------------- 41")])
from engine import data
ACT = [k for k in COLS if W[k] > .005]
gv = pd.Series(np.where(VG, .5, 1.), ix)
E41 = run("41 VIX/VIX3M gate (reference)", {k: gv for k in ACT})
wsh, wbb = W['shares'], W['buyback']
FREE = (1 - USE0).clip(0, 1)


def mon(s):
    s = s.copy(); s.index = s.index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=45); return s


def sleeve(gate, rets, cap=.12, wts=None):
    """gate: 0/1 series on ix; rets: {ticker: excess-return series}; wts: split of the sleeve. Size min(cap, free capital)."""
    wts = wts or {k: 1 / len(rets) for k in rets}
    sz = np.minimum(cap * gate, FREE)
    r = sum(wts[k] * rets[k] for k in rets) * sz - sz.diff().abs().fillna(0) * 1e-3
    return r, sz


def trades(flag):
    f = flag.astype(bool); st = f & ~f.shift(1, fill_value=False); return int(st.sum())


xr = lambda t: r_(t) - bill
egg = P.fred('APU0000708111').dropna()
ga = pv(mon(egg.pct_change(3) > .2))
print(f"\nCALM gate on {ga.mean():.0%} of days, {trades(ga)} entries; free capital on gate days median {FREE[ga > 0].median():.0%}, "
      f"< 12% on {int(((FREE < .12) & (ga > 0)).sum())} gate days")
cal, szc = sleeve(ga, {'CALM': xr('CALM')})
E45 = run("45c CALM 12% capped at free capital (reference)", cols={'calm': (cal, szc)}, wx=[1.])
e45u = run("45 CALM 12% uncapped (needs margin, old reference)", cols={'calm': (xr('CALM') * ga - ga.diff().abs().fillna(0) * 1e-3 * .12 / .12, ga)}, wx=[.12])

# ---------------------------------------------------------------- 68
print("\n=== 68: CALM exit when the 1-month egg change turns negative ===")
m1, m3 = egg.pct_change(), egg.pct_change(3)
gA = pv(mon((m3 > .2) & (m1 >= 0)))
on, lat = False, []
for d in egg.index:
    if not on and m3[d] > .2: on = True
    elif on and m1[d] < 0: on = False
    lat.append(on)
gB = pv(mon(pd.Series(lat, egg.index)))
cm = (1 + r_('CALM')).cumprod()
for lbl, g in (('fixed (3m > 20%)', ga), ('68a gate and 1m >= 0', gA), ('68b latch to first 1m < 0', gB)):
    g = g.astype(bool); st = g & ~g.shift(1, fill_value=False); en = g & ~g.shift(-1, fill_value=False)
    eps = [(a, b, cm[b] / cm[ix[ix.get_loc(a) - 1]] - 1) for a, b in zip(ix[st], ix[en])]
    print(f"  {lbl}: on {g.mean():.0%} of days, {len(eps)} episodes: " + ", ".join(f"{a:%Y-%m}..{b:%Y-%m} {r:+.0%}" for a, b, r in eps))
for lbl, g in (('68a gate and 1m >= 0', gA), ('68b latch to first 1m < 0', gB)):
    c, s = sleeve(g, {'CALM': xr('CALM')})
    e = run(f"{lbl} (capped)", cols={'calm': (c, s)}, wx=[1.]); judge('45c CALM reference', e, E45)

# ---------------------------------------------------------------- 69
print("\n=== 69: CALM through the ex-dividend date ===")
dv = data.dividends('CALM'); dv['ex'] = pd.to_datetime(dv.ex_dividend_date); dv = dv[dv.ex >= ix[0]].sort_values('ex')
pc = P.px('CALM', 'close'); pc.index = pd.to_datetime(pc.index)
rows = []
for _, x in dv.iterrows():
    if x.ex not in ix: continue
    d0 = ix[ix.get_loc(x.ex) - 1]; on = ga[x.ex] > 0
    tr = (pc[x.ex] + x.cash_amount) / pc[d0] - 1; dy = x.cash_amount / pc[d0]
    rows.append((x.ex, on, x.cash_amount, dy, tr))
R69 = pd.DataFrame(rows, columns=['ex', 'sleeve_on', 'div', 'yield', 'exday_total'])
print(R69.to_string(index=False, float_format=lambda v: f'{v:.4f}'))
Ron = R69[R69.sleeve_on]
print(f"  ex dates while the sleeve is on: {len(Ron)}; mean ex-day total return {Ron.exday_total.mean():+.2%}, mean yield {Ron['yield'].mean():.2%}")
print(f"  hold through, pre-tax: keeps the ex-day total return (sum {Ron.exday_total.sum():+.2%} per $1); exit before: gives it up and pays "
      f"2 x 10 bp per event ({len(Ron) * .2:.1f}%)")
print(f"  after tax (qualified dividend 15%, the price drop is a capital loss offset at the same 15% only if long-term): hold-through "
      f"tax drag {(.15 * Ron['yield']).sum():+.2%} per $1 vs exit-before short-term gain treatment of the round trip")
ex_set = set(Ron.ex)
x69 = xr('CALM').copy()
for d in ex_set: x69[d] = 0.          # in T-bills on the ex day: zero excess
c69 = x69 * szc - szc.diff().abs().fillna(0) * 1e-3 - pd.Series([(.002 * szc[d] if d in ex_set else 0.) for d in ix], ix)
run("69 CALM exit before ex-div (pre-tax)", cols={'calm': (c69, szc)}, wx=[1.])

# ---------------------------------------------------------------- 70
print("\n=== 70: capitulation exit on DVOL < 90-day median ===")
dvf = sorted(glob.glob('engine/.cache/deribit/dvol_btc_1d_*.parquet'))[-1]
DV = pd.read_parquet(dvf); print(f"  DVOL file {dvf}, columns {list(DV.columns)[:6]}, {DV.index.min()} .. {DV.index.max()}")
dvc = DV['close'] if 'close' in DV else DV.iloc[:, 0]
dvc.index = pd.to_datetime(dvc.index); dvc.index = dvc.index.tz_localize(None) if dvc.index.tz is not None else dvc.index
dvc = dvc.astype(float).sort_index(); lowv = pv(dvc < dvc.rolling(90).median()) > 0
pcap = B['pos btc capitulation'] > 0; stc = pcap & ~pcap.shift(1, fill_value=False)
g70 = pd.Series(1., ix); cut = False
for d in ix:
    if stc[d]: cut = False
    if pcap[d] and not stc[d] and lowv[d] and dvc.index.min() < d: cut = True
    if not pcap[d]: cut = False
    g70[d] = 0. if cut else 1.
for a in ix[stc]:
    ep = pcap[a:]; b = ep.index[(~ep).to_numpy().argmax() - 1] if (~ep).any() else ix[-1]
    full = B['btc capitulation'][a:b].sum(); short = (B['btc capitulation'] * g70)[a:b].sum()
    first = g70[a:b][g70[a:b] == 0].index.min()
    print(f"  episode {a:%Y-%m-%d}..{b:%Y-%m-%d}: live (NUPL latch) {full:+.1%} per $1, DVOL exit {short:+.1%} (exit {first})")
e70 = run("70 capitulation exit on DVOL < 90d median", {'btc capitulation': g70})

# ---------------------------------------------------------------- RSI(2) helpers (as long_only_streams2.mr)
def rsi2(x):
    d = x.diff(); u = d.clip(lower=0).ewm(alpha=.5).mean(); v = (-d).clip(lower=0).ewm(alpha=.5).mean(); return 100 - 100 / (1 + u / v)


def mr_pos(px):
    """1 while long: enter at the close when RSI(2) < 10 and close > SMA200, exit at the close when close > SMA5."""
    ent = (rsi2(px) < 10) & (px > px.rolling(200).mean()); ex = px > px.rolling(5).mean(); on = False; out = []
    for d in px.index:
        on = (on and not ex[d]) or (not on and ent[d]); out.append(float(on))
    return pd.Series(out, px.index)


def stream(pos, ret, c=1e-3):
    p = pos.shift(1).fillna(0)   # signal at close t, earns t+1
    return p * (ret - bill) - pos.diff().abs().fillna(0) * c, p

# ---------------------------------------------------------------- 71
print("\n=== 71: RSI(2) on the 3 most oversold top-50 names vs QQQ ===")
TOP = json.load(open('engine/.cache/top100_pit.json')); tk_ = pd.Series({pd.Timestamp(k): v[:50] for k, v in TOP.items()}).sort_index()
names = sorted({t for v in tk_ for t in v}); PX = {}
for t in names:
    try:
        s = P.px(t); s.index = pd.to_datetime(s.index); PX[t] = s
    except Exception:
        pass
PX = pd.DataFrame(PX).sort_index(); PX = PX[PX.index >= '2018-06-01']
mem = pd.DataFrame(False, PX.index, PX.columns)
for d in PX.index:
    j = tk_.index.searchsorted(d, side='right') - 1
    if j >= 0: mem.loc[d, [t for t in tk_.iloc[j] if t in mem.columns]] = True
RS = PX.apply(rsi2); S200 = PX.rolling(200).mean(); S5 = PX.rolling(5).mean()
held, Wt = [], pd.DataFrame(0., PX.index, PX.columns)
for d in PX.index:
    held = [t for t in held if not PX.at[d, t] > S5.at[d, t]]
    if len(held) < 3:
        c = RS.loc[d][(RS.loc[d] < 10) & (PX.loc[d] > S200.loc[d]) & mem.loc[d]].drop(held, errors='ignore').sort_values()
        held += list(c.index[:3 - len(held)])
    for t in held: Wt.at[d, t] = 1 / 3
RT = PX.pct_change().reindex(ix).fillna(0); Wt = Wt.reindex(ix).fillna(0)
p71 = Wt.shift(1).fillna(0); r71 = (p71 * RT).sum(1) - p71.sum(1) * bill - Wt.diff().abs().sum(1).fillna(0) * 1e-3
a71 = p71.sum(1)
pq = mr_pos(P.px('QQQ').pipe(lambda s: s.set_axis(pd.to_datetime(s.index)))).reindex(ix).fillna(0)
rq, aq = stream(pq, r_('QQQ'))
nt71 = int((Wt.diff() > 0).sum().sum())
print(f"  mega-3: {nt71} name entries, in market {(a71 > 0).mean():.0%} of days, mean use when on {a71[a71 > 0].mean():.0%}; QQQ: {trades(pq)} trades, "
      f"in market {(aq > 0).mean():.0%}")
for lbl, r, a in (('mega-3', r71, a71), ('QQQ', rq, aq)):
    print(f"    {lbl} per-$1 excess: IS {r[IS].sum():+.1%}, OOS {r[~IS].sum():+.1%}, without its 3 best days {r.drop(r.nlargest(3).index).sum():+.1%}")
for w in (.1, .2):
    s71, a71c = r71 * np.minimum(1, FREE / w), a71 * np.minimum(1, FREE / w)
    e = run(f"71 RSI(2) mega-3 at {w:.0%} (from the stack)", cols={'rsi2m': (s71, a71c)}, wx=[w])
    cq = run(f"71 CONTROL RSI(2) QQQ at {w:.0%}", cols={'rsi2q': (rq * np.minimum(1, FREE / w), aq * np.minimum(1, FREE / w))}, wx=[w])
    judge('QQQ RSI(2) control', e, cq)
    x = e - EB; print(f"    diff vs baseline without its 3 best diff days: {x.drop(x.nlargest(3).index).sum():+.2%} (all {x.sum():+.2%})")

# ---------------------------------------------------------------- 73
print("\n=== 73: RSI(2) dip buy on IBIT while BTC > 200-day average ===")
bk = pd.read_parquet('engine/.cache/crypto/kl_spot_BTCUSDT.parquet'); bi = pd.to_datetime(bk.index)
print(f"  kl_spot index {bi[:3].tolist()} ... ({len(bk)} rows)")
bc = pd.Series(bk.c.astype(float).to_numpy(), bi)
if bi.tz is None: bc.index = bc.index.tz_localize('UTC')
if (pd.Series(bi).diff().median() >= pd.Timedelta(hours=20)):    # daily candles labelled by open time: close ~ 19:00 ET same date
    bc = bc.shift(1).dropna()                                         # use the prior candle's close (~19:00 ET the day before): no look-ahead
    bc.index = bc.index.tz_localize(None).normalize()
else:
    bc = bc.tz_convert('America/New_York'); bc = bc[bc.index.hour <= 15].groupby(bc[bc.index.hour <= 15].index.tz_localize(None).normalize()).last()
bpx = bc.reindex(ix).ffill()
ib = P.px('IBIT'); ib.index = pd.to_datetime(ib.index)
ret73 = bpx.pct_change().fillna(0); ret73[ret73.index >= ib.index.min() + pd.Timedelta(days=1)] = ib.pct_change().reindex(ix).fillna(0)[ret73.index >= ib.index.min() + pd.Timedelta(days=1)]
b200 = bc.rolling(200).mean().reindex(ix).ffill()
ent = (rsi2(bpx) < 10) & (bpx > b200); ex_ = bpx > bpx.rolling(5).mean(); on = False; pp = []
for d in ix:
    on = (on and not ex_[d]) or (not on and ent[d]); pp.append(float(on))
p73 = pd.Series(pp, ix); r73, a73 = stream(p73, ret73)
ov = (a73 > 0) & (B['pos btc sleeve'] > 0); ovg = (a73 > 0) & (B['pos btc sleeve gated'] > 0)
print(f"  {trades(p73)} trades ({trades(p73[IS])} IS / {trades(p73[~IS])} OOS), in market {(a73 > 0).mean():.0%}; overlap with the ungated BTC sleeve "
      f"{ov.sum() / max(1, (a73 > 0).sum()):.0%}, gated {ovg.sum() / max(1, (a73 > 0).sum()):.0%}; per $1 IS {r73[IS].sum():+.1%} OOS {r73[~IS].sum():+.1%}")
for w in (.1, .2):
    k = np.minimum(1, FREE / w)
    e = run(f"73 IBIT RSI(2) dip at {w:.0%}", cols={'ibrsi': (r73 * k, a73 * k)}, wx=[w])
    gb = 1 + w * a73 * k / W['btc sleeve']
    c = run(f"73 CONTROL same capital in the ungated BTC sleeve", {'btc sleeve': pd.Series(1 + w / W['btc sleeve'], ix)})
    judge('more ungated BTC sleeve', e, c)

# ---------------------------------------------------------------- 74
print("\n=== 74: VITL as half the CALM sleeve ===")
vx = xr('VITL'); vfirst = P.px('VITL').index.min()
on_ = ga > 0
print(f"  VITL from {vfirst}; on CALM gate days: CALM mean daily {xr('CALM')[on_].mean() * 1e4:+.1f} bp, VITL {vx[on_ & (ix > pd.Timestamp(vfirst))].mean() * 1e4:+.1f} bp; "
      f"off: CALM {xr('CALM')[~on_].mean() * 1e4:+.1f}, VITL {vx[~on_ & (ix > pd.Timestamp(vfirst))].mean() * 1e4:+.1f}")
c74, s74 = sleeve(ga, {'CALM': xr('CALM'), 'VITL': vx.where(ix > pd.Timestamp(vfirst), xr('CALM'))})
e74 = run("74 CALM 6% + VITL 6% (capped)", cols={'calm': (c74, s74)}, wx=[1.]); judge('45c CALM reference', e74, E45)

# ---------------------------------------------------------------- 75
print("\n=== 75: buyback 12% per-name cap, overflow to the next-ranked authorization ===")
EA = pd.read_csv('engine/reports/buyback_authsize_rows.csv', parse_dates=['filed']).dropna(subset=['oc'])
EA['td'] = ix[np.minimum(ix.searchsorted(EA.filed) + 1, len(ix) - 1)]; EA = EA[EA.filed >= ix[0] - pd.Timedelta(days=5)]
spy = data.bars('SPY'); spy.index = pd.to_datetime(spy.index).normalize()
EA['x'] = EA.oc + (spy.close / spy.open - 1).reindex(EA.td).values - .001 - bill.reindex(EA.td).values
EA['q'] = (EA.sz >= .05) & (EA.mcap >= 1e9)
print(f"  rows {len(EA)}, qualified {int(EA.q.sum())}; days with a qualified name {EA[EA.q].td.nunique()}")
oc_, ac_, oo_, ao_, nover = {}, {}, {}, {}, 0
for d, g in EA.groupby('td'):
    q = g[g.q]
    if not len(q): continue
    sl = min(.12, wbb / len(q)); used = sl * len(q); pnl = sl * q.x.sum()
    oc_[d], ac_[d] = pnl / wbb, used / wbb
    left = wbb - used; nx = g[~g.q].sort_values('sz', ascending=False)
    p2, u2 = 0., 0.
    for _, r in nx.iterrows():
        if left <= 1e-9: break
        s2 = min(.12, left); p2 += s2 * r.x; u2 += s2; left -= s2
    nover += int(u2 > 0)
    oo_[d], ao_[d] = (pnl + p2) / wbb, (used + u2) / wbb
ser = lambda m: pd.Series(m).reindex(ix).fillna(0)
print(f"  days the cap binds: {int((ser(ac_) < .999).sum())}; days overflow finds a next-ranked name: {nover}")
c75 = run("75 CONTROL buyback 12% cap, cut to the stack", Om2={'buyback': ser(oc_)}, Am2={'buyback': ser(ac_)})
e75 = run("75 buyback 12% cap, overflow to next-ranked", Om2={'buyback': ser(oo_)}, Am2={'buyback': ser(ao_)})
judge('cap control', e75, c75)
print("done")
