"""US dollar effect on every technique (2026-12-26: "check the dollar index and check it effect it has on everyone of our strategies"),
report engine/reports/dollar_effect.md. Same streams and layout as rates_effect.py: the main mix (mix_sweep.md, IS Sharpe >= 3.1
weights) and every sleeve of mix_unlevered.py (long and short), daily excess over DTB3, 2020-03 -> 2026-12. IS = 2020-23, OOS 2024+.
Dollar: UUP (Invesco DB US Dollar Index Bullish ETF, tracks the ICE DXY futures, tradable and known at each close) for regimes and the
gate; FRED DTWEXBGS (Fed broad trade-weighted dollar) only as a same-day cross-check, because FRED posts it about a week late.
1) Regimes, prior close: UUP 63-day change (< -2% / flat / > +2%), 20-day change (< -1% / flat / > +1%), above / below its 200-day mean.
   Per bucket: Sharpe, Sharpe without that bucket's 5 best days, median day, share of the stream's top-5% days vs share of days.
2) Same day: excess return on the 10% biggest UUP / DTWEXBGS rises and falls (mean, median) and OLS beta bp per +1% dollar move.
3) Gate: stream to bills in its worst IS (2020-23) bucket of the two trend regimes when that bucket's IS Sharpe < 0, read OOS once.
Usage: python -m engine.experiments.dollar_effect > engine/reports/dollar_effect.txt"""
src = open('engine/experiments/swing_wheel/mix_sweep.py').read()
exec(src[:src.index('print(f"overlay activity')])
import engine.data as D_

W0 = np.array([dict(zip(O.columns, [.72, .22, 0, .04, 0, 0, .18, .20, .44]))[c] for c in O.columns])
E = pd.concat([pd.Series(ev(W0), ix, name='MAIN MIX'), ALL], axis=1).loc[:, lambda d: ~d.columns.duplicated()]
dtb3 = D_.fred('DTB3'); dtb3.index = pd.to_datetime(dtb3.index)
E = E.sub(dtb3.sort_index().shift().reindex(ix, method='ffill') / 100 / 252, axis=0)   # excess over the 3-month bill

u = D_.bars('UUP', '2018-01-01').adj_close; u.index = pd.to_datetime(u.index)          # adjusted is split-only; UUP pays ~1 distribution/yr
b = D_.fred('DTWEXBGS'); b.index = pd.to_datetime(b.index); b = b.sort_index().ffill()
same = pd.DataFrame({'UUP': u.pct_change(), 'DTWEXBGS': b.pct_change()}).reindex(ix) * 100   # %, the day's own move (sensitivity only)
p = lambda s: s.shift().reindex(ix, method='ffill')                                     # known at the prior close
REG = {
    'UUP 63d change': pd.cut(p(u / u.shift(63) - 1), [-9, -.02, .02, 9], labels=['falling', 'flat', 'rising']),
    'UUP 20d change': pd.cut(p(u / u.shift(20) - 1), [-9, -.01, .01, 9], labels=['falling', 'flat', 'rising']),
    'UUP vs 200d mean': pd.cut(p(u / u.rolling(200).mean() - 1), [-9, 0, 9], labels=['below', 'above']),
}
ann = 252 ** .5
shr = lambda e: e.mean() / e.std() * ann if len(e) > 20 and e.std() > 0 else np.nan


def years(m):
    y = sorted(set(ix[m].year)); return f"{y[0]}-{y[-1]}" if y else ""


print(f"days {len(ix)} {ix[0].date()} -> {ix[-1].date()}; streams {list(E.columns)}")
print("UUP by year: " + ", ".join(f"{y} {u[u.index.year == y].iloc[-1] / u[u.index.year == y].iloc[0] - 1:+.1%}" for y in sorted(set(ix.year))))
for name, g in REG.items():
    print(f"\n=== {name} (prior close) ===")
    print("  buckets: " + ", ".join(f"{k} {(g == k).sum()}d [{years(g == k)}, IS {((g == k) & IS).sum()} / OOS {((g == k) & ~IS).sum()}]" for k in g.cat.categories))
    print(f"  {'stream':26s} " + " | ".join(f"{k:>7s}: Sh / ex5 / med bp / top5% share" for k in g.cat.categories))
    for c in E:
        e, top = E[c], E[c] >= E[c].quantile(.95)
        cells = []
        for k in g.cat.categories:
            m = (g == k).to_numpy(); x = e[m]
            cells.append(f"{shr(x):5.2f} {shr(x.drop(x.nlargest(5).index)):5.2f} {x.median() * 1e4:6.1f} {top[m].sum() / max(top.sum(), 1):4.0%}/{m.mean():3.0%}")
        print(f"  {c[:26]:26s} " + " | ".join(f"{s:>40s}" for s in cells))

print("\n=== same-day dollar moves (%): mean / median excess bp on the 10% biggest rises and falls; OLS beta bp per +1% ===")
for k in same:
    d = same[k]; up, dn = d >= d.quantile(.9), d <= d.quantile(.1)
    print(f"\n  {k}: rise days >= {d.quantile(.9):+.2f}%, fall days <= {d.quantile(.1):+.2f}%")
    for c in E:
        e = E[c]; ok = d.notna()
        X = np.c_[np.ones(ok.sum()), d[ok]]; bt, res = np.linalg.lstsq(X, e[ok], rcond=None)[:2]
        se = (res[0] / (ok.sum() - 2) * np.linalg.inv(X.T @ X)[1, 1]) ** .5 if len(res) else np.nan
        print(f"    {c[:26]:26s} rise {e[up].mean() * 1e4:6.1f} / {e[up].median() * 1e4:6.1f} | fall {e[dn].mean() * 1e4:6.1f} / {e[dn].median() * 1e4:6.1f}"
              f" | beta {bt[1] * 1e4:+6.1f} (t {bt[1] / se:+5.1f}) | IS beta {np.polyfit(d[ok & IS], e[ok & IS], 1)[0] * 1e4:+6.1f}"
              f" OOS {np.polyfit(d[ok & ~IS], e[ok & ~IS], 1)[0] * 1e4:+6.1f}")

print("\n=== gate: bills in the worst IS bucket if its IS Sharpe < 0 (Sharpe IS -> gated | OOS -> gated, OOS days dropped) ===")
for name in ('UUP 63d change', 'UUP 20d change'):
    g = REG[name]
    print(f"\n  {name}")
    for c in E:
        e = E[c]; s = {k: shr(e[IS & (g == k)]) for k in g.cat.categories}
        k = min(s, key=lambda k: s[k] if s[k] == s[k] else 9)
        if not s[k] < 0:
            print(f"    {c[:26]:26s} no IS bucket below 0 (worst {k} {s[k]:.2f})"); continue
        eg = e.where(g != k, 0.)
        print(f"    {c[:26]:26s} skip {k:8s} IS {shr(e[IS]):5.2f} -> {shr(eg[IS]):5.2f} | OOS {shr(e[~IS]):5.2f} -> {shr(eg[~IS]):5.2f}, "
              f"ex best 10 {shr(e[~IS].drop(e[~IS].nlargest(10).index)):5.2f} -> {shr(eg[~IS].drop(eg[~IS].nlargest(10).index)):5.2f} ({((g == k) & ~IS).mean() / (~IS).mean():.0%} of OOS days)")

print("\n=== UUP 63d change, Sharpe / ex5 split IS | OOS (does a bucket effect repeat out of sample?) ===")
g = REG['UUP 63d change']
for c in E:
    e = E[c]
    cell = lambda m: f"{shr(e[m]):5.2f} {shr(e[m].drop(e[m].nlargest(5).index)):5.2f}"
    print(f"  {c[:26]:26s} " + " | ".join(f"{k}: IS {cell(IS & (g == k))} OOS {cell(~IS & (g == k))}" for k in g.cat.categories))

# User 2026-12-26: "we could use more leverage if its going down no?" Leverage L on falling-dollar days (UUP 63d < -2%, prior
# close) vs constant leverage with the same average exposure. Borrowed part pays DTB3 + 1.5% (IBKR-like); E is already over DTB3.
print("\n=== leverage on falling-dollar days vs constant leverage at the same average exposure (main mix, margin DTB3 + 1.5%) ===")
rf = dtb3.sort_index().shift().reindex(ix, method='ffill') / 100 / 252
fall = (REG['UUP 63d change'] == 'falling').to_numpy()
lev = lambda L: E['MAIN MIX'] * L - np.maximum(L - 1, 0) * .015 / 252 + rf
dd = lambda r: ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min()
ex10 = lambda r: shr(r.drop(r.nlargest(10).index) - rf)
row = lambda lbl, r: print(f"  {lbl:34s} full {cagr(r):6.1%} Sh {shr(r - rf):4.2f} DD {dd(r):6.1%} | IS {cagr(r[IS]):6.1%} {shr(r[IS] - rf[IS]):4.2f}"
                           f" | OOS {cagr(r[~IS]):6.1%} {shr(r[~IS] - rf[~IS]):4.2f} DD {dd(r[~IS]):6.1%} | ex best 10 Sh {ex10(r):4.2f}")
row("1x (main mix)", lev(1.))
for L in (1.25, 1.5, 2.):
    m = 1 + (L - 1) * fall.mean()
    row(f"{L}x on falling-dollar days", lev(pd.Series(np.where(fall, L, 1.), ix)))
    row(f"  constant {m:.2f}x (same exposure)", lev(m))
    row(f"  {L}x on rising-dollar days", lev(pd.Series(np.where((REG['UUP 63d change'] == 'rising').to_numpy(), L, 1.), ix)))
