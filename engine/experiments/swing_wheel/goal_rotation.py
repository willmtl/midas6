"""Classic growth / cyclical / safety rotation applied to the main strategy (user 2026-12-26: "test it all"). Phase from prior-close
gauges, each ratio vs its own 200-session mean: XLY/XLP (risk appetite), HYG/IEF (credit), CPER/GLD (copper/gold); safety = 2 of 3
below; cyclical = not safety and IWM/QQQ above its mean (small caps leading); growth = the rest. Uses:
  2. overlays x m on safety days (alone, per gauge, and on top of the VIX / VIX3M > 1.05 x0.5 candidate)
  3. idle collateral (fraction f of equity, earning bills in the main) parked in the phase ETF: growth QQQ, cyclical IWM/XLF/XLI,
     safety TLT; control = always QQQ, so the rotation is judged against plain beta
  4. hedge sleeve: h of equity in TLT or GLD (minus bills) on safety days
Weights refit with the main objective (max IS CAGR, IS Sharpe >= 3.1), bound 1, no margin; goal and strict rules as round 6.
Point 1 (wheel underlying by phase) is goal_rotation_wheel.py.
shortcut: ETF total return = adj_close change + cash dividend / prior adj_close (dividends not split-adjusted; none of these ETFs
split in the window).
Usage: python -W ignore engine/experiments/swing_wheel/goal_rotation.py > engine/reports/goal_rotation.txt"""
src = open('engine/experiments/swing_wheel/goal_round6.py').read()
exec(src[:src.index('for th in')])


def tr(tk):
    b = D_.bars(tk); c = b.adj_close.astype(float); c.index = pd.to_datetime(c.index).normalize()
    dv = D_.dividends(tk)
    d = pd.Series(0., c.index)
    if len(dv):
        d = dv.groupby(pd.to_datetime(dv['ex_dividend_date']))['cash_amount'].sum().reindex(c.index).fillna(0)
    return c, ((c + d) / c.shift(1) - 1)


C, R = {}, {}
for tk in ('XLY', 'XLP', 'HYG', 'IEF', 'CPER', 'GLD', 'IWM', 'QQQ', 'XLF', 'XLI', 'TLT'):
    C[tk], R[tk] = tr(tk)
lag = lambda s: s.shift(1).reindex(ix.union(s.index)).ffill().reindex(ix).to_numpy()
weak = lambda a, b: lag((C[a] / C[b]) < (C[a] / C[b]).rolling(200).mean()).astype(bool)
GA = {'XLY/XLP weak': weak('XLY', 'XLP'), 'HYG/IEF weak': weak('HYG', 'IEF'), 'CPER/GLD weak': weak('CPER', 'GLD')}
safe = sum(g.astype(int) for g in GA.values()) >= 2
cyc = ~safe & ~weak('IWM', 'QQQ'); grow = ~safe & ~cyc
ret = lambda tk: R[tk].reindex(ix).fillna(0).to_numpy()
print(f"\nphase share of days: growth {grow.mean():.0%}, cyclical {cyc.mean():.0%}, safety {safe.mean():.0%}; "
      + ", ".join(f"{k} {v.mean():.0%}" for k, v in GA.items()))
print("safety days by year: " + " ".join(f"{y}:{safe[ix.year == y].mean():.0%}" for y in sorted(set(ix.year))))
print("cyclical days by year: " + " ".join(f"{y}:{cyc[ix.year == y].mean():.0%}" for y in sorted(set(ix.year))))
vix = ratio > 1.05

print("\n== 2. overlays x m on rotation risk-off days")
for m in (0, .5):
    show(f"overlays x{m} on safety (2 of 3)", Gv, np.where(safe, m, 1.)[:, None])
    for k, g in GA.items(): show(f"overlays x{m} on {k}", Gv, np.where(g, m, 1.)[:, None])
show("VIX/VIX3M > 1.05 x0.5 (candidate)", Gv, np.where(vix, .5, 1.)[:, None])
for m in (0, .5):
    show(f"candidate + safety x{m}", Gv, np.minimum(np.where(vix, .5, 1.), np.where(safe, m, 1.))[:, None])


def show_e(lbl, e):   # fixed-weight variants: main weights, no refit (the sleeve sits outside the overlay fit)
    s = st(e); goal = s[0] >= s0[0] and s[1] >= s0[1] and s[4] >= s0[4] and s[5] >= s0[5] and s[6] >= s0[6]
    strict = all(a >= b - 1e-9 for a, b in zip(s, s0))
    pb = np.mean([(cg(e[i], bv[i]) > cg(e0[i], bv[i])) & (sha(e[i]) > sha(e0[i])) for i in BI]) if goal else np.nan
    x = e + bv; dd = (np.cumprod(1 + x) / np.maximum.accumulate(np.cumprod(1 + x)) - 1).min()
    print(f"{lbl:42s}| {s[0]:6.1%} {s[1]:4.2f} {dd:6.1%} | {s[2]:6.1%} {s[3]:4.2f} | {s[4]:6.1%} {s[5]:4.2f} | {s[6]:4.2f} | "
          f"{'YES' if goal else 'no ':3s} | {'YES' if strict else 'no ':3s} | {pb:4.0%}")


def sleeve(pos, r, cost=2e-4):   # excess over bills of an ETF position (fraction of equity), 2 bp per unit turnover
    return pos * (r - bv) - np.abs(np.diff(pos, prepend=0)) * cost


print("\n== 3. idle collateral parked in the phase ETF (main weights, on top of bills)")
show_e("main strategy", e0)
cycr = (ret('IWM') + ret('XLF') + ret('XLI')) / 3
sw = np.diff(safe * 2 + cyc, prepend=0) != 0   # a phase switch sells one ETF and buys another
phase_r = np.where(safe, ret('TLT'), np.where(cyc, cycr, ret('QQQ')))
for f in (.25, .5, 1.):
    show_e(f"f={f} rotation QQQ / cyclicals / TLT", e0 + sleeve(np.full(len(ix), f), phase_r) - sw * 2 * f * 2e-4)
    show_e(f"f={f} rotation, safety = bills", e0 + sleeve(np.where(safe, 0, f), np.where(cyc, cycr, ret('QQQ'))))
    show_e(f"f={f} control: always QQQ", e0 + sleeve(np.full(len(ix), f), ret('QQQ')))

print("\n== 4. hedge sleeve on safety days (main weights)")
for tk in ('TLT', 'GLD'):
    for h in (.1, .2, .3):
        show_e(f"{tk} {h:.0%} on safety days", e0 + sleeve(np.where(safe, h, 0), ret(tk)))
        show_e(f"{tk} {h:.0%} always (control)", e0 + sleeve(np.full(len(ix), h), ret(tk)))
