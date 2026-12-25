"""Margin allowed, no liquidation risk (user 2026-12-25: "using options or using margin is fine, just not overlevered into potential
liquidation risk"). mix_unlevered.py sleeves with sum of weights <= cap (1 / 1.25 / 1.5 / 2; 2 = Reg-T overnight limit), the part
above 1 a margin loan at bills + 1%. Weights picked on IS 2020-23, OOS 2024+ read once.
Liquidation check per mix (gross = sum of weights, an upper bound: every sleeve fully invested): drop of the held book that hits
25% maintenance, (1 - .25 g) / (.75 g); against the worst day and worst 5 days of the mix per unit of gross, and a crash day
(stocks / ETFs / options sleeves -20%, BTC -40%, shorts +20% against).
Shortcut: options sleeves (stack calendars, bull call) taken at -20% in the crash, not a full loss of premium; maintenance flat 25%.
Usage: python -m engine.experiments.swing_wheel.mix_margin > engine/reports/mix_margin.txt"""
src = open('engine/experiments/swing_wheel/mix_unlevered.py').read()
exec(src[:src.index('print(f"\\nrow')])
BTC = [c for c in ALL if c.startswith('btc')]


def risk(w, cols, e):
    g = w.sum(); dstar = 1. if g <= 1 else (1 - .25 * g) / (.75 * g)
    crash = sum(v * (.4 if c in BTC else .2) for c, v in zip(cols, w))
    x = e + bill; w5 = ((1 + x).rolling(5).apply(np.prod, raw=True) - 1).min()
    return (f"    gross {g:.2f}; margin call at a {dstar:.0%} drop of the book; worst day {x.min():+.1%} ({x.min() / g:+.1%} of book), "
            f"worst 5 days {w5:+.1%}; crash day -{crash:.0%} of equity -> {'MARGIN CALL' if crash / g >= dstar else 'no call'}")


gl = 1 + .02 * pd.Series((M != 0).sum(0), ix) + .1 * (S.bb != 0) + .4 * (S.nb != 0)
print(f"live 58.1% mix: gross peak {gl.max():.2f} ({gl.idxmax().date()}, intraday), p99 {gl.quantile(.99):.2f}; "
      f"margin call at a {(1 - .25 * gl.max()) / (.75 * gl.max()):.0%} drop of the book at that peak")
row("58.1% mix (live)", S.G + .2 * S.P + .1 * S.bb + .4 * S.nb - .7 * .005 / 252)
for name, E in (('LONG ONLY', LONG), ('WITH SHORTING', ALL)):
    ws = fit(E, osh); ws = ws / ws.sum(); m = osh(E[IS].to_numpy() @ ws)
    for cap in (1., 1.25, 1.5, 2.):
        print(f"\n=== {name}, gross <= {cap} ===")
        brw = lambda w: max(w.sum() - 1, 0) * .01 / 252
        W = [(f'max Sharpe mix x{cap}', ws * cap),
             ('max CAGR, IS Sharpe >= 80% of max', fit(E, lambda e: ocg(e) if osh(e) >= .8 * m else -1e9, ws, cap)),
             ('max CAGR, IS max DD >= -12%', fit(E, lambda e: ocg(e) if odd(e) >= -.12 else -1e9, ws, cap))]
        for lbl, w in W:
            e = pd.Series(E.to_numpy() @ w, ix) - brw(w); row(lbl, e)
            print("    weights: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(E.columns, w) if v > .005))
            print(risk(w, E.columns, e))
