"""Goal round 6: VIX term-structure gate on the main strategy. Rounds 1-5 gated on trend, 5d vol, VXN level and realized vol; never on
backwardation (VIX / VIX3M, FRED VIXCLS / VXVCLS, prior close), the classic stress-onset signal. Candidates: stack x level while ratio
> 0.95 / 1.0 / 1.05 (level 0..1 fitted, on top of the main 5d guard); overlays x m (0 / 0.5) while ratio > threshold; and the 5d guard
swapped for the ratio gate. Main objective (max IS CAGR, IS Sharpe >= 3.1), bound 1, no margin. Goal rule as round 3, strict rule,
bootstrap for passes.
Usage: python -W ignore engine/experiments/swing_wheel/goal_round6.py > engine/reports/goal_round6.txt"""
src = open('engine/experiments/swing_wheel/goal_regime.py').read()
exec(src[:src.index('print(f"regimes on')])


def fred(sid):
    v = pd.read_parquet(sorted(glob.glob(f'engine/.cache/fred/{sid}_*.parquet'))[-1])
    return v.set_index(pd.to_datetime(v['date']))['value'] if 'date' in v else v.iloc[:, 0]


r = (fred('VIXCLS') / fred('VXVCLS')).dropna()
ratio = r.shift(1).reindex(ix.union(r.index)).ffill().reindex(ix).to_numpy()
print(f"VIX / VIX3M > 0.95 on {(ratio > .95).mean():.0%} of days, > 1.0 {(ratio > 1).mean():.0%}, > 1.05 {(ratio > 1.05).mean():.0%}; missing {np.isnan(ratio).mean():.0%}")
print(f"main: {' '.join(f'{x:.3f}' for x in s0)}  (full CAGR, Sharpe, IS CAGR, Sharpe, OOS CAGR, Sharpe, ex best 10 Sharpe)")
print(f"{'candidate':42s}| full CAGR Sharpe DD | IS CAGR Sharpe | OOS CAGR Sharpe | ex10 | goal | strict | boot | weights")


def show(lbl, G, mult=None):
    w, f = fitw(G, mult); e = evp(w, G, mult); s = st(e)
    goal = s[0] >= s0[0] and s[1] >= s0[1] and s[4] >= s0[4] and s[5] >= s0[5] and s[6] >= s0[6]
    strict = all(a >= b - 1e-9 for a, b in zip(s, s0))
    pb = np.mean([(cg(e[i], bv[i]) > cg(e0[i], bv[i])) & (sha(e[i]) > sha(e0[i])) for i in BI]) if goal else np.nan
    x = e + bv; dd = (np.cumprod(1 + x) / np.maximum.accumulate(np.cumprod(1 + x)) - 1).min()
    print(f"{lbl:42s}| {s[0]:6.1%} {s[1]:4.2f} {dd:6.1%} | {s[2]:6.1%} {s[3]:4.2f} | {s[4]:6.1%} {s[5]:4.2f} | {s[6]:4.2f} | "
          f"{'YES' if goal else 'no ':3s} | {'YES' if strict else 'no ':3s} | {pb:4.0%} | " + " ".join(f"{v:.2f}" for v in w))
    return f


for th in (.95, 1., 1.05):
    c = ratio > th
    for lv in (0, .5):
        show(f"stack x{lv} while ratio > {th} (+ 5d guard)", Gv * np.where(c, lv, 1.))
        show(f"stack x{lv} while ratio > {th} (no 5d guard)", Gfull * np.where(c, lv, 1.))
    for m in (0, .5):
        show(f"overlays x{m} while ratio > {th}", Gv, np.where(c, m, 1.)[:, None])
