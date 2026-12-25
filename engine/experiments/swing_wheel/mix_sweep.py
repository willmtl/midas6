"""Idle capital to the stack, no leverage (user 2026-12-25: "keep improving our cagr and sharpe without leverage/margin for now").
mix_unlevered.py gives every technique a fixed slice that sits in bills on its idle days. Here each overlay takes w x its activity
that day (shares: open trades / 20; buyback: trade days; BTC legs: their position, known the day before) and the stack holds the
rest, so positions never exceed equity (IS max of the overlays' total use <= 1, full-period max printed). Noise band, rsi2, CEF and
bull call keep their slice every day (activity not known before the open / not tracked). Changing the stack's size costs 2 bp
(5 bp in the check). Overlay weights picked on IS 2020-23 (coordinate moves of 2%), OOS 2024+ read once.
Usage: python -m engine.experiments.swing_wheel.mix_sweep > engine/reports/mix_sweep.txt"""
src = open('engine/experiments/swing_wheel/mix_unlevered.py').read()
exec(src[:src.index('print(f"\\nrow')])
O = LONG.drop(columns='stack'); A = pd.DataFrame(1., ix, O.columns)
A['shares'] = (nopen / 20).clip(upper=1); A['buyback'] = (S.bb != 0).astype(float)
for c in ('btc sleeve gated', 'btc sleeve', 'btc capitulation'): A[c] = B['pos ' + c]
Ov, Av, Gv = O.to_numpy(), A.to_numpy(), S.G.to_numpy()


def ev(w, cost=2e-4, m=slice(None)):
    s = np.clip(1 - Av @ w, 0, 1); e = Ov @ w + s * Gv - np.abs(np.diff(s, prepend=s[0])) * cost
    return e[m]


def fit2(obj, w):
    best = obj(ev(w, m=IS))
    while True:
        moved = False
        for i in range(len(w)):
            for d in (.02, -.02):
                v = w.copy(); v[i] = min(max(v[i] + d, 0), 1)
                if v[i] == w[i] or (Av[IS] @ v).max() > 1: continue
                f = obj(ev(v, m=IS))
                if f > best + 1e-9: w, best, moved = v, f, True
        if not moved: return w


def best_of(obj, starts=()):                                         # constrained objectives start from a feasible point (max Sharpe)
    return max([fit2(obj, np.full(len(O.columns), s)) for s in (0, .04)] + [fit2(obj, w) for w in starts], key=lambda w: obj(ev(w, m=IS)))


print(f"overlay activity (share of days active): " + ", ".join(f"{c} {(A[c] > 0).mean():.0%}" for c in O.columns))
print(f"\nrow                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year {sorted(set(ix.year))}")
row("stack alone", S.G)
row("prior best unlevered (fixed slices)", LONG @ np.array([.6, 0, .1, .06, .02, 0, 0, 0, .22, 0]))
W = [('max Sharpe', best_of(osh)), ('max CAGR', best_of(ocg))]
for t in (2.9, 3.1, 3.3): W.append((f'max CAGR, IS Sharpe >= {t}', best_of(lambda e, t=t: ocg(e) if osh(e) * 252 ** .5 >= t else -1e9, [W[0][1]])))
W.append(('max CAGR, IS max DD >= -10%', best_of(lambda e: ocg(e) if odd(e) >= -.10 else -1e9, [W[0][1]])))
for lbl, w in W:
    e = pd.Series(ev(w), ix); row(lbl, e)
    s = np.clip(1 - Av @ w, 0, 1)
    print(f"    overlays: " + ", ".join(f"{c} {v:.0%}" for c, v in zip(O.columns, w) if v > .005)
          + f" | stack weight mean {s.mean():.0%}, min {s.min():.0%}; overlays' max use {(Av @ w).max():.0%} (IS {(Av[IS] @ w).max():.0%})")
    row("    same, 5 bp per stack change", pd.Series(ev(w, 5e-4), ix))
