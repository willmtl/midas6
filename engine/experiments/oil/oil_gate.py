"""Oil on the main strategy (user 2026-12-26: "explore oil more ... oil price could change our strategy or gate some of them").
Baseline = adopted main (goal_round6: overlays x0.5 after VIX / VIX3M > 1.05, weights refit). Oil inputs, all prior close:
WTI spot (FRED DCOILWTICO), OVX (FRED OVXCLS), curve proxy = USO minus USL return (USO holds the front month, USL a 12-month
strip: USO beating USL = backwardation, lagging = contango). Candidates set before the run:
  1. overlays x0 / x0.5 while an oil condition holds (weights refit);  2. stack x0.5 while it holds;
  3. buy-only oil sleeves at a fixed weight (stack holds the rest): XLE, USO, SCO (2x inverse crude = buy-only short oil),
     XLE 'down' wheel (wheel_diversify_equity.csv), and XLE / USO only while backwardated.
Goal = full and OOS CAGR and Sharpe and ex best 10 days >= main; strict = also IS; bootstrap P(better) for passes.
Usage: python -W ignore engine/experiments/oil/oil_gate.py > engine/reports/oil_gate.txt"""
src = open('engine/experiments/swing_wheel/goal_round6.py').read()
exec(src[:src.index('for th in')])

M6 = np.where(ratio > 1.05, .5, 1.)[:, None]
W6, _ = fitw(Gv, M6)
e0 = evp(W6, Gv, M6); s0 = st(e0)
x0 = e0 + bv; print(f"\nbaseline (adopted main) weights {W6}: {' '.join(f'{x:.3f}' for x in s0)}, DD {(np.cumprod(1 + x0) / np.maximum.accumulate(np.cumprod(1 + x0)) - 1).min():.1%}")


def csv(sid):
    v = pd.read_csv(f'engine/.cache/fred/{sid}.csv', index_col=0, parse_dates=True).iloc[:, 0]
    return pd.to_numeric(v, errors='coerce').dropna()


lag = lambda s: s.shift(1).reindex(ix.union(s.index)).ffill().reindex(ix).to_numpy()
bars = lambda t: (lambda c: c.set_axis(pd.to_datetime(c.index).normalize()))(D_.bars(t, '2015-01-01').adj_close.astype(float))
wti, ovx = csv('DCOILWTICO'), csv('OVXCLS')
w20, w63 = lag(wti / wti.shift(20) - 1), lag(wti / wti.shift(63) - 1)
ov, ovr = lag(ovx), lag(ovx / ovx.rolling(252).median())
uso, usl = bars('USO'), bars('USL')
crv = lag(uso.pct_change(63) - usl.pct_change(63))
C = {'WTI 63d > +25%': w63 > .25, 'WTI 63d < -25%': w63 < -.25, 'WTI 20d > +15%': w20 > .15, 'WTI 20d < -15%': w20 < -.15,
     'OVX > 50': ov > 50, 'OVX > 1.5x its 1y median': ovr > 1.5,
     'contango (USO-USL 63d < -2%)': crv < -.02, 'backwardation (USO-USL 63d > +2%)': crv > .02}
for k, c in C.items():
    print(f"  {k:36s} on {np.mean(c):5.1%} of days, IS {np.mean(c[IS]):5.1%}, OOS {np.mean(c[~IS]):5.1%}")

print("\n== 1. overlays cut while oil condition")
for k, c in C.items():
    for m in (0, .5):
        show(f"ovl x{m} {k}"[:42], Gv, M6 * np.where(c, m, 1.)[:, None])
print("\n== 2. stack x0.5 while oil condition")
for k, c in C.items():
    show(f"stack x.5 {k}"[:42], Gv * np.where(c, .5, 1.), M6)

print("\n== 3. buy-only oil sleeves at fixed weight (main weights, stack holds the rest)")
bx = bill.reindex(ix).fillna(0).to_numpy()
ex = lambda t: (bars(t).pct_change().reindex(ix).fillna(0).to_numpy() - bx)
wq = pd.read_csv('engine/reports/wheel_diversify_equity.csv', index_col=0, parse_dates=True)['XLE down']
SL = {'XLE': ex('XLE'), 'USO': ex('USO'), 'SCO (short oil, buy-only)': ex('SCO'),
      'XLE down wheel': wq.pct_change().reindex(ix).fillna(0).to_numpy() - bx}
bk = crv > .02
Ov0, Av0 = Ov, Av
for k, r in list(SL.items()) + [('XLE while backwardated', SL['XLE'] * bk), ('USO while backwardated', SL['USO'] * bk)]:
    a = (np.abs(r) > 0).astype(float) if 'backward' in k else np.ones(len(ix))
    Ov, Av = np.c_[Ov0, r], np.c_[Av0, a]
    Mu = np.c_[M6 * np.ones((len(ix), Ov0.shape[1])), np.ones(len(ix))]
    for w in (.05, .1, .2):
        W = np.r_[W6, w]; e = evp(W, Gv, Mu); s = st(e)
        goal = s[0] >= s0[0] and s[1] >= s0[1] and s[4] >= s0[4] and s[5] >= s0[5] and s[6] >= s0[6]
        print(f"  {k:28s} {w:4.0%}: {' '.join(f'{x:.3f}' for x in s)} goal {'YES' if goal else 'no'}  corr with main {np.corrcoef(r, e0)[0, 1]:+.2f}")
Ov, Av = Ov0, Av0

print("\n== 4. main by year on oil-condition days: mean daily main return (bp) on vs off, days on")
for k, c in C.items():
    row = []
    for y in sorted(set(ix.year)):
        m = ix.year == y
        row.append(f"{y}:{1e4 * e0[m & c].mean():+.0f}/{1e4 * e0[m & ~c].mean():+.0f}({(m & c).sum()})" if (m & c).sum() else f"{y}:-")
    print(f"  {k:36s} " + ' '.join(row))
