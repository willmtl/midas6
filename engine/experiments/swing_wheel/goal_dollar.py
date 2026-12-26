"""Goal: the dollar as an indicator for the main strategy (user goal 2026-12-26: "find a way to use the dollar as indicator to make our
strategy better"). Baseline = adopted main (goal_round6: overlays x0.5 after VIX / VIX3M > 1.05, weights refit). Dollar = UUP (ETF on
the ICE DXY futures), prior close; FRED's broad dollar posts a week late, so not used. Candidates set before the run, from
dollar_effect.md (BTC sleeves and capitulation buying weaker in both halves while the dollar rises; the mix loses ~37 bp per +1%
dollar day):
  1. BTC legs (gated, ungated, capitulation) x m while UUP 63d change > +2% (m 0 / 0.5), or x1.5 while < -2%.
  2. all overlays x m while UUP 63d > +2%.
  3. stack x level while UUP 20d > +1% / 63d > +2% (level 0 / 0.5).
  4. UUP as a buy-only hedge sleeve, weight fitted 0..0.3 (activity 1 every day).
Each candidate refits the 9 overlay weights (max IS CAGR at IS Sharpe >= 3.1), no margin. Goal = full and OOS CAGR and Sharpe and ex
best 10 days >= main; strict = also IS; bootstrap P(better CAGR and Sharpe) for passes. Threshold band checked for any pass.
Usage: python -W ignore engine/experiments/swing_wheel/goal_dollar.py > engine/reports/goal_dollar.txt"""
src = open('engine/experiments/swing_wheel/goal_round6.py').read()
exec(src[:src.index('for th in')])

M6 = np.where(ratio > 1.05, .5, 1.)[:, None]
W6, _ = fitw(Gv, M6)
e0 = evp(W6, Gv, M6); s0 = st(e0)
x0 = e0 + bv; print(f"\nbaseline (adopted main) weights {W6}: {' '.join(f'{x:.3f}' for x in s0)}, DD {(np.cumprod(1 + x0) / np.maximum.accumulate(np.cumprod(1 + x0)) - 1).min():.1%}")

u = D_.bars('UUP', '2018-01-01').adj_close.astype(float); u.index = pd.to_datetime(u.index).normalize()
chg = lambda n: (u / u.shift(n) - 1).shift(1).reindex(ix).to_numpy()
c63, c20 = chg(63), chg(20)
btc = np.array([c in ('btc sleeve gated', 'btc sleeve', 'btc capitulation') for c in O.columns])
print(f"UUP 63d > +2% on {(c63 > .02).mean():.0%} of days, < -2% {(c63 < -.02).mean():.0%}; 20d > +1% {(c20 > .01).mean():.0%}")


def legs(cond, m, which=btc):
    return M6 * np.where(cond[:, None] & which[None, :], m, 1.)


print("\n== 1. BTC legs by dollar trend")
for th in (.02,):
    for m in (0, .5):
        show(f"BTC legs x{m} while UUP 63d > +{th:.0%}", Gv, legs(c63 > th, m))
    show(f"BTC legs x1.5 while UUP 63d < -{th:.0%}", Gv, legs(c63 < -th, 1.5))
print("\n== 2. all overlays by dollar trend")
for m in (0, .5):
    show(f"overlays x{m} while UUP 63d > +2%", Gv, legs(c63 > .02, m, np.ones(len(btc), bool)))
print("\n== 3. stack by dollar trend")
for cn, c in (('UUP 20d > +1%', c20 > .01), ('UUP 63d > +2%', c63 > .02)):
    for lv in (0, .5):
        show(f"stack x{lv} while {cn}", Gv * np.where(c, lv, 1.), M6)

print("\n== 4. UUP hedge sleeve (buy-only, weight w of equity every day, stack holds the rest)")
ur = (u.pct_change().reindex(ix).fillna(0) - bill.reindex(ix).fillna(0)).to_numpy()
Ov0, Av0 = Ov, Av
Ov, Av = np.c_[Ov0, ur], np.c_[Av0, np.ones(len(ix))]
M6u = np.c_[M6 * np.ones((len(ix), len(btc))), np.ones(len(ix))]
for w in (.05, .1, .2, .3):
    W = np.r_[W6, w]; e = evp(W, Gv, M6u); s = st(e)
    goal = s[0] >= s0[0] and s[1] >= s0[1] and s[4] >= s0[4] and s[5] >= s0[5] and s[6] >= s0[6]
    print(f"  UUP {w:.0%}: {' '.join(f'{x:.3f}' for x in s)} goal {'YES' if goal else 'no'} | weights {np.round(W, 2)}")
Ov, Av = Ov0, Av0

print("\n== 5. robustness of the BTC rule: threshold x lookback band (weights refit), then fixed main weights (no refit)")
for n in (42, 63, 126):
    cn = chg(n)
    for th in (0, .01, .02, .03, .04):
        for m in (0, .5):
            show(f"BTC x{m} while UUP {n}d > +{th:.0%}", Gv, legs(cn > th, m))
for m in (0, .5):
    e = evp(W6, Gv, legs(c63 > .02, m)); s = st(e)
    print(f"  fixed main weights, BTC x{m} while UUP 63d > +2%: {' '.join(f'{x:.3f}' for x in s)}")

print("\n== 6. by year: main vs BTC x0.5 / x0 while UUP 63d > +2% (fixed main weights), CAGR and the BTC legs' P&L on the gated days")
eh, ez = evp(W6, Gv, legs(c63 > .02, .5)), evp(W6, Gv, legs(c63 > .02, 0))
g = c63 > .02
for y in sorted(set(ix.year)):
    m = (ix.year == y)
    print(f"  {y}: gated days {g[m].mean():4.0%} | main {cg(e0[m], bv[m]):6.1%} | x0.5 {cg(eh[m], bv[m]):6.1%} | x0 {cg(ez[m], bv[m]):6.1%}"
          f" | main sum on gated days {e0[m & g].sum():+6.1%}, x0 {ez[m & g].sum():+6.1%}")
d = e0 - ez
print(f"  daily difference main - x0: 10 biggest gains given up {np.sort(d)[-10:].sum():+.1%}, 10 biggest losses avoided {-np.sort(d)[:10].sum():+.1%}, total {d.sum():+.1%}")

print("\n== 7. controls: is the dollar just BTC's own trend or the stock trend? Same BTC-leg cut on other conditions (weights refit)")
cm = pd.read_parquet('engine/.cache/onchain_btc/cm_btc.parquet')
bp = (cm['PriceUSD'] if 'PriceUSD' in cm else cm['CapMrktCurUSD']).astype(float); bp.index = pd.to_datetime(bp.index).normalize()
b63 = (bp / bp.shift(63) - 1).shift(1).reindex(ix, method='ffill').to_numpy()
q63 = (qc / qc.shift(63) - 1).shift(1).reindex(ix).to_numpy()
du = c63 > .02
CTL = {'BTC 63d < 0': b63 < 0, 'QQQ 63d < 0': q63 < 0, 'QQQ < 200d': below,
       'UUP 63d > +2% and BTC 63d >= 0': du & (b63 >= 0), 'UUP 63d > +2% and QQQ 63d >= 0': du & (q63 >= 0)}
for cn, c in CTL.items():
    print(f"  {cn}: {c.mean():.0%} of days, overlap with UUP 63d > +2% {(c & du).sum() / max(c.sum(), 1):.0%}")
    for m in (0, .5):
        show(f"BTC x{m} while {cn}", Gv, legs(c, m))
