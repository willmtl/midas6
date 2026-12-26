"""Classic rotation on the shares leg (4% rule + 3%-day swing entries, pullback10; user 2026-12-26: "for our 4% rule maybe we
should rotate depending on the condition or use it as a rotation signal"). Baseline = main strategy with the VIX / VIX3M > 1.05
overlays x0.5 gate (goal_round6). Each candidate filters the shares-leg trades at entry, re-applies the 20-open cap, rebuilds the
leg and refits the overlay weights (main objective, bound 1, no margin). Candidates:
  a. market phase at entry (goal_rotation.py gauges): skip entries on safety days / on cyclical days / size x0.5 on safety days
  b. phase-matched names: growth phase only XLK/XLC names, cyclical phase only XLY/XLF/XLI/XLE/XLB, safety only XLV/XLP/XLU;
     and the softer "skip growth + cyclical names on safety days"
  c. sector strength as the signal: only names whose SPDR sector / SPY is above its 200-session mean (prior close)
Ticker -> SPDR sector: engine/.cache/ticker_spdr_sector.csv (current SPDR holdings + 61 names mapped by hand); unmapped = kept.
shortcut: today's sector for every year (no point-in-time GICS; FISV/PYPL/XYZ moved to financials, META/GOOGL to XLC in 2018).
Usage: python -W ignore engine/experiments/swing_wheel/goal_rotation_shares.py > engine/reports/goal_rotation_shares.txt"""
src = open('engine/experiments/swing_wheel/goal_round6.py').read()
exec(src[:src.index('for th in')])
src = open('engine/experiments/swing_wheel/goal_rotation.py').read()
exec(src[src.index('def tr('):src.index('vix = ratio')])

sec = pd.read_csv('engine/.cache/ticker_spdr_sector.csv').drop_duplicates('t').set_index('t').etf
BK = {'XLK': 'growth', 'XLC': 'growth', 'XLY': 'cyclical', 'XLF': 'cyclical', 'XLI': 'cyclical', 'XLE': 'cyclical', 'XLB': 'cyclical',
      'XLV': 'safety', 'XLP': 'safety', 'XLU': 'safety', 'XLRE': 'safety'}
TT = TT.reset_index(drop=True); d_in = pd.to_datetime(TT.d_in)
pos = np.clip(ix.searchsorted(d_in), 0, len(ix) - 1)                 # gauges are prior-close arrays on ix
ph_in = np.where(safe, 'safety', np.where(cyc, 'cyclical', 'growth'))[pos]
etf = TT.t.map(sec); bk = etf.map(BK).fillna('unknown').to_numpy()
spy = D_.bars('SPY').adj_close.astype(float); spy.index = pd.to_datetime(spy.index).normalize()
strong = {}
for e in BK:
    c = D_.bars(e).adj_close.astype(float); c.index = pd.to_datetime(c.index).normalize(); rel = c / spy
    strong[e] = lag(rel > rel.rolling(200).mean()).astype(bool)
sec_strong = np.array([strong[e][p] if e in strong else True for e, p in zip(etf, pos)])
r = TT.r.to_numpy(); oos = (d_in >= '2024-01-01').to_numpy()
print(f"\n{len(TT)} shares-leg trades; sector mapped {np.mean(bk != 'unknown'):.0%}")
print("per-trade return by group: n, median, p10 / p90, win, median IS / OOS")
for lbl, m in [(f"phase {p}", ph_in == p) for p in ('growth', 'cyclical', 'safety')] + \
              [(f"names {b}", bk == b) for b in ('growth', 'cyclical', 'safety', 'unknown')] + \
              [("phase-matched", bk == ph_in), ("sector strong", sec_strong), ("sector weak", ~sec_strong)]:
    x = r[m]
    if len(x): print(f"  {lbl:16s} {len(x):4d} {np.median(x):+6.1%} {np.quantile(x, .1):+6.1%} / {np.quantile(x, .9):+6.1%} {np.mean(x > 0):4.0%}"
                     f"  {np.median(r[m & ~oos]) if (m & ~oos).any() else np.nan:+6.1%} / {np.median(r[m & oos]) if (m & oos).any() else np.nan:+6.1%}")

j = list(O.columns).index('shares'); vixm = np.where(ratio > 1.05, .5, 1.)[:, None]
O0, A0 = Ov.copy(), Av.copy()


def leg(filt, size=None):                                            # shares leg columns for the kept trades, cap 20 re-applied
    keep, open_ = np.zeros(len(TT), bool), []
    for i in d_in.sort_values(kind='stable').index:
        open_ = [o for o in open_ if o > TT.d_in[i]]
        if filt[i] and len(open_) < 20: keep[i] = True; open_.append(TT.d_out[i])
    sz = np.ones(len(TT)) if size is None else size
    Mk_ = M[keep] * sz[keep, None]; n_ = ((M[keep] != 0) * sz[keep, None]).sum(0)
    return Mk_.sum(0) * .5 - n_ / 20 * bv, np.clip(n_ / 20, 0, 1)


def run(lbl, filt, size=None):
    global Ov, Av
    Ov, Av = O0.copy(), A0.copy(); Ov[:, j], Av[:, j] = leg(filt, size)
    show(lbl, Gv, vixm)


run("all trades, cap re-applied (check)", np.ones(len(TT), bool))
e0 = evp(np.array([.86, .24, 0, .04, 0, 0, .20, .20, .44]), Gv, vixm); s0 = st(e0)   # baseline = main with the VIX gate
print(f"baseline main + VIX gate: {' '.join(f'{x:.3f}' for x in s0)}")
print(f"{'candidate':42s}| full CAGR Sharpe DD | IS CAGR Sharpe | OOS CAGR Sharpe | ex10 | goal | strict | boot | weights")
run("all trades (refit)", np.ones(len(TT), bool))
print("== a. market phase at entry")
run("skip entries on safety days", ph_in != 'safety')
run("skip entries on cyclical days", ph_in != 'cyclical')
run("only entries on growth days", ph_in == 'growth')
run("size x0.5 on safety days", np.ones(len(TT), bool), np.where(ph_in == 'safety', .5, 1.))
run("size x1.5 on safety days (contrarian)", np.ones(len(TT), bool), np.where(ph_in == 'safety', 1.5, 1.))
print("== b. phase-matched names")
run("only phase-matched names", (bk == ph_in) | (bk == 'unknown'))
run("safety days: skip growth + cyclical names", ~((ph_in == 'safety') & np.isin(bk, ['growth', 'cyclical'])))
print("== c. sector strength signal")
run("only sector / SPY above 200d", sec_strong)
run("only sector / SPY below 200d (contrarian)", ~sec_strong | (bk == 'unknown'))
print("== control for the x1.5 pass (150 of 171 trades are on safety days)")
run("size x1.5 on every trade (control)", np.ones(len(TT), bool), np.full(len(TT), 1.5))
