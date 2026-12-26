"""Ideas 41-52 and 66 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: capital allocation between the main strategy's sleeves,
no leverage (bh.py harness: main weights w0, rerun live stack; the stack holds what the overlays do not use, so any cut goes to the
stack unless a row says otherwise). Scaling a column by g: O = g O, A = g A, minus 10 bp per unit change of g x activity (BTC legs:
as xh.btcgate, 30 bp); shortcut: the per-$1 streams are scaled daily.
  41 overlays x0.5 while VIX / VIX3M > 1.05 (prior close; the goal_round6 candidate): freed capital to the stack / T-bills / GLD.
  42 BTC legs (all three) x1 when the 60-day BTC-QQQ daily correlation < 0.3, x0.5 above 0.6, linear between (prior day);
     neighbours 0.2 / 0.5 and 0.4 / 0.7.
  43 overlay priority queue: only matters on days the overlays want more than equity (counted).
  44 shares-leg new trade size = free capital (stack share, baseline prior day) / free slots (20 - open), instead of 3.6%.
  45 CALM 12% while the egg price 3-month change > +20% (n_crypto.py recheck), funded from the stack / the BTC legs / all overlays
     pro rata.
  46 cash floor 3 / 5 / 8% in T-bills always (overlays scaled to <= 1 - floor). 47 stack floor 30% (overlays scaled to <= 70%).
  48 a column losing > 1.2x its IS max drawdown (own per-$1 stream) goes to half weight until a new high.
  49 >= 3 overlays on at once (activity > 0, prior day) -> every overlay x0.8.
  50 top-50 (point-in-time) 20-day cross-sectional dispersion above its trailing 252-day 2/3 quantile: shares leg x1.25; below
     the 1/3 quantile: x0.75.
  51 capitulation leg size by NUPL depth at entry (NUPL = 1 - 1 / MVRV; x clip(-NUPL / 0.15, 0.5, 1.5) per episode).
  52 / 66 BTC legs together <= 40% of equity (and BTC + CALM <= 40% with the 45 CALM sleeve)."""
import os, json
exec(open('engine/experiments/ideas100c/bh.py').read())
base_rows()
COLS = list(O0.columns); W = dict(zip(COLS, w0))
BL = ['btc sleeve gated', 'btc sleeve', 'btc capitulation']
r_ = lambda t: P.px(t).pct_change().reindex(ix).fillna(0)
USE0 = pd.Series(A0.to_numpy() @ w0, ix)
print(f"\noverlays' use at w0: median {USE0.median():.0%}, max {USE0.max():.0%}; columns with weight: "
      + ", ".join(f"{k} {v:.0%}" for k, v in W.items() if v > .005))


def scaled(gm):
    Om, Am = {}, {}
    for k, g in gm.items():
        g = g.reindex(ix).fillna(1.).clip(lower=0)
        if k in BL:
            p = B['pos ' + k]; Om[k] = g * B[k] - g * p * bill - g.diff().abs().fillna(0) * p * 3e-3; Am[k] = g * p
        else:
            Om[k] = g * O0[k] - g.diff().abs().fillna(0) * A0[k] * 1e-3; Am[k] = g * A0[k]
    return Om, Am


def run(lbl, gm=None, cols=None, wx=(), Om2=None, Am2=None):
    Om, Am = scaled(gm or {})
    Om.update(Om2 or {}); Am.update(Am2 or {})
    e, _ = ext(lbl, cols or {}, list(wx), refit=False, Omod=Om, Amod=Am)
    x = e - EB
    print(f"    diff vs baseline: IS sum {x[IS].sum() * 100:+.2f}%, OOS sum {x[~IS].sum() * 100:+.2f}%, without its 10 best diff days "
          f"{x.drop(x.nlargest(10).index).sum() * 100:+.2f}%; top-5 drawdowns " +
          ", ".join(f"{c:+.1%}" for _, _, c in dd_eps(e)))
    return e


def dd_eps(e, n=5):
    q = (1 + e + bill).cumprod(); out, used = [], pd.Series(False, ix); dd = q / q.cummax() - 1
    for _ in range(n):
        t = dd[~used].idxmin(); pk = q[:t].idxmax(); rec = q[t:][q[t:] >= q[pk]]
        end = rec.index[0] if len(rec) else ix[-1]; used[(ix >= pk) & (ix <= end)] = True; out.append((pk, t, float(dd[t])))
    return out


print("  baseline top-5 drawdowns: " + ", ".join(f"{a:%Y-%m-%d} {c:+.1%}" for a, _, c in dd_eps(EB)))
_fr = lambda s: P.fred(s)
rt = (_fr('VIXCLS') / _fr('VXVCLS')).dropna()
VG = pv(rt > 1.05).astype(bool)
print(f"VIX/VIX3M > 1.05 (prior close) on {VG.mean():.1%} of days, {int((VG & ~VG.shift(1, fill_value=False)).sum())} episodes")
gld = r_('GLD') - bill

# ---------------------------------------------------------------- 41
print("\n=== 41: overlays x0.5 while VIX/VIX3M > 1.05; where the freed capital goes ===")
gv = pd.Series(np.where(VG, .5, 1.), ix)
GM41 = {k: gv for k in COLS if W[k] > .005}
E41 = run("41 gate, freed -> stack", GM41)
fr41 = (USE0 * (1 - gv)).clip(lower=0)
print(f"  freed capital on gate days: median {fr41[VG].median():.0%} of equity")
e41b = run("41 gate, freed -> T-bills", GM41, {'cash41': (0 * bill, fr41)}, [1.])
judge('gate -> stack', e41b, E41)
e41g = run("41 gate, freed -> GLD", GM41, {'gld41': (fr41 * gld, fr41)}, [1.])
judge('gate -> stack', e41g, E41)

# ---------------------------------------------------------------- 42
print("\n=== 42: BTC legs by 60-day BTC-QQQ correlation ===")
bq = f(btc).pct_change().reindex(ix)
cr = bq.rolling(60).corr(qq).shift(1)
print(f"  correlation median {cr.median():.2f}; < 0.3 on {(cr < .3).mean():.0%}, > 0.6 on {(cr > .6).mean():.0%} of days")
for lo, hi in ((.3, .6), (.2, .5), (.4, .7)):
    g = (1 - .5 * ((cr - lo) / (hi - lo)).clip(0, 1)).fillna(1.)
    run(f"42 BTC x by corr {lo}/{hi}", {k: g for k in BL})

# ---------------------------------------------------------------- 43
print("\n=== 43: overlay priority queue ===")
print(f"  days the overlays want more than equity at w0: {(USE0 > 1).sum()} (> 95%: {(USE0 > .95).sum()}, > 90%: {(USE0 > .9).sum()}); "
      f"the queue never binds -> no test")

# ---------------------------------------------------------------- 44
print("\n=== 44: shares-leg slot size = free capital / free slots ===")
kk = capped(20); idx_k = np.flatnonzero(kk)
din = pd.to_datetime(TT.d_in).dt.normalize()
STK = (1 - USE0).clip(0, 1).shift(1).fillna(1.); NO = nopen.shift(1).fillna(0)
wsh = W['shares']
sz = np.ones(len(TT))
for i in idx_k:
    d = din.iloc[i]
    if d < ix[0]: continue
    j = ix.searchsorted(d); j = min(j, len(ix) - 1)
    free, slots = float(STK.iloc[j]), max(20 - float(NO.iloc[j]), 1)
    sz[i] = 20 * free / slots / wsh
s_k = sz[kk]
print(f"  new trade size vs fixed 3.6%: median x{np.median(s_k):.2f}, p10 x{np.quantile(s_k, .1):.2f}, p90 x{np.quantile(s_k, .9):.2f}")
M2 = M[kk] * s_k[:, None]; op = (M[kk] != 0) * s_k[:, None]
a44 = pd.Series(op.sum(0), ix) / 20
o44 = pd.Series(M2.sum(0), ix) * .5 - a44 * bill
run("44 slot size by free cash", Om2={'shares': o44}, Am2={'shares': a44})

# ---------------------------------------------------------------- 45
print("\n=== 45: CALM 12% (egg price 3m > +20%): funded from stack / BTC legs / overlays pro rata ===")
def mon(s):
    s = s.copy(); s.index = s.index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=45); return s
ga = pv(mon(P.fred('APU0000708111').pct_change(3) > .2))
cal = (r_('CALM') - bill) * ga
print(f"  CALM on {ga.mean():.0%} of days")
BX = sum(A0[k] * W[k] for k in BL)
E45 = run("45 CALM 12% from the stack", cols={'calm': (cal, ga)}, wx=[.12])
gb = (1 - .12 * ga / BX.where(BX > 0)).clip(0, 1).fillna(1.)
run("45 CALM 12% from the BTC legs", {k: gb for k in BL}, {'calm': (cal, ga)}, [.12])
gp_ = (1 - .12 * ga / USE0.where(USE0 > 0)).clip(0, 1).fillna(1.)
run("45 CALM 12% from all overlays pro rata", {k: gp_ for k in COLS if W[k] > .005}, {'calm': (cal, ga)}, [.12])

# ---------------------------------------------------------------- 46 / 47
print("\n=== 46: cash floor; 47: stack floor ===")
print(f"  overdraft days at w0 (overlays > 100% of equity): {(USE0 > 1).sum()}")
for fl in (.03, .05, .08):
    g = (np.minimum(1, (1 - fl) / USE0.where(USE0 > 0))).fillna(1.)
    print(f"  floor {fl:.0%}: overlays cut on {(g < 1).sum()} days")
    run(f"46 cash floor {fl:.0%}", {k: g for k in COLS if W[k] > .005}, {'floor': (0 * bill, pd.Series(fl, ix))}, [1.])
g = (np.minimum(1, .7 / USE0.where(USE0 > 0))).fillna(1.)
print(f"  stack floor 30%: overlays cut on {(g < 1).sum()} days ({(g[~IS] < 1).sum()} OOS)")
run("47 stack floor 30%", {k: g for k in COLS if W[k] > .005})

# ---------------------------------------------------------------- 48
print("\n=== 48: column regime-break cap (loss > 1.2x its IS max drawdown -> half until a new high) ===")
GM48 = {}
for k in [c for c in COLS if W[c] > .005]:
    q = (1 + O0[k] + bill * A0[k]).cumprod(); dd = q / q.cummax() - 1
    lim = 1.2 * dd[IS].min()
    st = np.ones(len(ix)); on = False
    for i in range(1, len(ix)):
        if not on and dd.iloc[i - 1] < lim: on = True
        if on and dd.iloc[i - 1] >= -1e-12: on = False
        st[i] = .5 if on else 1.
    st = pd.Series(st, ix); GM48[k] = st
    print(f"  {k}: IS max DD {dd[IS].min():.1%}, full {dd.min():.1%}; half on {(st < 1).sum()} days ({(st[IS] < 1).sum()} IS, {(st[~IS] < 1).sum()} OOS)")
run("48 regime-break cap", GM48)

# ---------------------------------------------------------------- 49
print("\n=== 49: >= 3 overlays on at once -> each x0.8 ===")
act = [k for k in COLS if W[k] > .005]
non = (A0[act] > 0).sum(1)
g49 = pd.Series(np.where(non >= 3, .8, 1.), ix)
print(f"  overlays on (activity > 0): " + ", ".join(f"{k} {(A0[k] > 0).mean():.0%}" for k in act) + f"; >= 3 on {(non >= 3).mean():.0%} of days")
non4 = (A0[[k for k in act if k != 'bull call']] > 0).sum(1)       # bull call keeps its slice every day: count it out as a check
g49b = pd.Series(np.where(non4 >= 3, .8, 1.), ix)
print(f"  without the always-on bull call: >= 3 on {(non4 >= 3).mean():.0%} of days")
run("49 >= 3 on -> x0.8", {k: g49 for k in act})
run("49 >= 3 on (bull call not counted) -> x0.8", {k: g49b for k in act})

# ---------------------------------------------------------------- 50
print("\n=== 50: top-50 dispersion -> shares leg x1.25 / x0.75 ===")
TOP = json.load(open('engine/.cache/top100_pit.json')); tk_ = pd.Series({pd.Timestamp(k): v[:50] for k, v in TOP.items()}).sort_index()
names = sorted({t for v in tk_ for t in v}); RT = {}
for t in names:
    try:
        RT[t] = P.px(t).pct_change()
    except Exception:
        pass
RT = pd.DataFrame(RT); RT.index = pd.to_datetime(RT.index); RT = RT.reindex(ix)
mem = pd.DataFrame(False, ix, RT.columns)
for d in ix:
    j = tk_.index.searchsorted(d, side='right') - 1
    if j >= 0: mem.loc[d, [t for t in tk_.iloc[j] if t in mem.columns]] = True
xs = RT.where(mem).std(1)
dsp = xs.rolling(20).mean()
lo_, hi_ = dsp.rolling(252, min_periods=120).quantile(1 / 3), dsp.rolling(252, min_periods=120).quantile(2 / 3)
g50 = pd.Series(np.where(dsp > hi_, 1.25, np.where(dsp < lo_, .75, 1.)), ix).shift(1).fillna(1.)
print(f"  names with bars {RT.shape[1]} of {len(names)}; members per day median {mem.sum(1).median():.0f}; x1.25 on {(g50 > 1).mean():.0%}, "
      f"x0.75 on {(g50 < 1).mean():.0%} of days")
run("50 dispersion -> shares x1.25 / x0.75", {'shares': g50})

# ---------------------------------------------------------------- 51
print("\n=== 51: capitulation weight by NUPL depth at entry ===")
cm = pd.read_parquet('engine/.cache/onchain_btc/cm_btc.parquet'); cm.index = pd.to_datetime(cm.index).tz_localize(None).normalize()
nupl = (1 - 1 / cm.CapMVRVCur.astype(float))
pc = B['pos btc capitulation'] > 0; st_ = pc & ~pc.shift(1, fill_value=False)
g51 = pd.Series(1., ix); cur = 1.
for d in ix:
    if st_[d]:
        nu = float(nupl.asof(d - pd.Timedelta(days=1))); cur = float(np.clip(-nu / .15, .5, 1.5))
        ep = B['btc capitulation'][d:][pc[d:]]
        print(f"  entry {d:%Y-%m-%d}: NUPL {nu:+.2f} -> x{cur:.2f}; leg P&L over the episode (per $1) {ep.sum():+.1%}")
    g51[d] = cur
run("51 capitulation x NUPL depth", {'btc capitulation': g51})
print("  n = 3 episodes (fragile, < 10)")

# ---------------------------------------------------------------- 52 / 66
print("\n=== 52 / 66: BTC legs together <= 40% of equity ===")
print(f"  BTC legs' use at w0: median when on {BX[BX > 0].median():.0%}, max {BX.max():.0%}, > 40% on {(BX > .4).sum()} days ({(BX[~IS] > .4).sum()} OOS)")
g66 = (np.minimum(1, .4 / BX.where(BX > 0))).fillna(1.)
run("66 BTC legs <= 40%", {k: g66 for k in BL})
NX = BX + .12 * ga
g52 = (np.minimum(1, .4 / NX.where(NX > 0))).fillna(1.)
print(f"  BTC + CALM 12% > 40% on {(NX > .4).sum()} days")
e52 = run("52 BTC + CALM <= 40% (CALM 12% from the stack, both scaled)", {k: g52 for k in BL}, {'calm': (cal * g52, ga * g52)}, [.12])
judge('45 CALM 12% from the stack', e52, E45)
