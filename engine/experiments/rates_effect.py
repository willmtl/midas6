"""Short- and long-term rate effect on every technique (2026-12-26: "lets study the short term and long term rate effect on all our
techniques"), report engine/reports/rates_effect.md.
Streams: the main mix (mix_sweep.md, IS Sharpe >= 3.1 weights) and every sleeve of mix_unlevered.py (long and short), daily excess
over bills, 2020-03 -> 2026-12. Rates from FRED: DTB3 (3-month bill), DGS10 (10-year), 2-year = DGS10 - T10Y2Y, curve = T10Y2Y.
1) Regimes, known at the prior close: bill level, bill 63-day change, 10y level, 10y 63-day change, curve sign. Per bucket: days,
   Sharpe, Sharpe without that bucket's 5 best days, median day, share of the stream's top-5% days vs share of days (tails, not means).
2) Same day: excess return on the 10% of days with the biggest 10y / 2y rise and fall (mean, median), and OLS beta per +10 bp.
3) Gate: drop a stream to bills in its worst IS (2020-23) trend bucket when that bucket's IS Sharpe < 0, read OOS 2024+ once.
4) Bill carry: what the bill rate adds to total CAGR (mechanical: idle capital and margin cash earn it).
Bills: the mix scripts' `bill` is BIL's unadjusted close change (~0%/yr, distributions dropped), so their streams are total returns,
not excess; the stack accrues DTB3 on its cash (engine/backtest.py). Here excess = stream - DTB3/252 (prior day).
Caveat: the level regimes line up with calendar years (zero rates 2020-21, hikes 2022-23, high/cutting 2024+), so they are one path,
not repeated samples; the 63-day trend buckets alternate and are the only ones a gate can be tested on.
Usage: python -m engine.experiments.rates_effect > engine/reports/rates_effect.txt"""
src = open('engine/experiments/swing_wheel/mix_sweep.py').read()
exec(src[:src.index('print(f"overlay activity')])
import engine.data as D_

W0 = np.array([dict(zip(O.columns, [.72, .22, 0, .04, 0, 0, .18, .20, .44]))[c] for c in O.columns])
E = pd.concat([pd.Series(ev(W0), ix, name='MAIN MIX'), ALL], axis=1).loc[:, lambda d: ~d.columns.duplicated()]

r = pd.DataFrame({k: D_.fred(k) for k in ('DTB3', 'DGS10', 'T10Y2Y')})
r.index = pd.to_datetime(r.index); r = r.sort_index().ffill()
r['DGS2'] = r.DGS10 - r.T10Y2Y
same = r.diff().reindex(ix) * 100                                     # bp, the day's own move (not tradable, sensitivity only)
p = r.shift().reindex(ix, method='ffill')                             # known at the prior close
rf = p.DTB3 / 100 / 252
E = E.sub(rf, axis=0)                                                 # real excess over the 3-month bill
ch = (r - r.shift(63)).shift().reindex(ix, method='ffill')
REG = {
    'bill level': pd.cut(p.DTB3, [-1, 1, 4, 99], labels=['<1%', '1-4%', '>=4%']),
    'bill 63d change': pd.cut(ch.DTB3, [-99, -.25, .25, 99], labels=['cutting', 'flat', 'hiking']),
    '10y level': pd.cut(p.DGS10, [-1, 2, 4, 99], labels=['<2%', '2-4%', '>=4%']),
    '10y 63d change': pd.cut(ch.DGS10, [-99, -.25, .25, 99], labels=['falling', 'flat', 'rising']),
    'curve 10y-2y': pd.cut(p.T10Y2Y, [-99, 0, 99], labels=['inverted', 'normal']),
}
ann = 252 ** .5
shr = lambda e: e.mean() / e.std() * ann if len(e) > 20 and e.std() > 0 else np.nan


def years(m):
    y = sorted(set(ix[m].year)); return f"{y[0]}-{y[-1]}" if y else ""


print(f"days {len(ix)} {ix[0].date()} -> {ix[-1].date()}; streams {list(E.columns)}")
for name, g in REG.items():
    print(f"\n=== {name} (prior close) ===")
    print("  buckets: " + ", ".join(f"{b} {(g == b).sum()}d [{years(g == b)}, IS {((g == b) & IS).sum()} / OOS {((g == b) & ~IS).sum()}]" for b in g.cat.categories))
    print(f"  {'stream':26s} " + " | ".join(f"{b:>7s}: Sh / ex5 / med bp / top5% share" for b in g.cat.categories))
    for c in E:
        e, top = E[c], E[c] >= E[c].quantile(.95)
        cells = []
        for b in g.cat.categories:
            m = (g == b).to_numpy(); x = e[m]
            cells.append(f"{shr(x):5.2f} {shr(x.drop(x.nlargest(5).index)):5.2f} {x.median() * 1e4:6.1f} {top[m].sum() / max(top.sum(), 1):4.0%}/{m.mean():3.0%}")
        print(f"  {c[:26]:26s} " + " | ".join(f"{s:>40s}" for s in cells))

print("\n=== same-day rate moves (bp): mean / median excess bp on the 10% biggest rises and falls; OLS beta bp per +10 bp ===")
for k in ('DGS10', 'DGS2', 'DTB3'):
    d = same[k]; up, dn = d >= d.quantile(.9), d <= d.quantile(.1)
    print(f"\n  {k}: rise days >= {d.quantile(.9):+.1f} bp, fall days <= {d.quantile(.1):+.1f} bp")
    for c in E:
        e = E[c]; ok = d.notna()
        X = np.c_[np.ones(ok.sum()), d[ok]]; b, res = np.linalg.lstsq(X, e[ok], rcond=None)[:2]
        se = (res[0] / (ok.sum() - 2) * np.linalg.inv(X.T @ X)[1, 1]) ** .5 if len(res) else np.nan
        print(f"    {c[:26]:26s} rise {e[up].mean() * 1e4:6.1f} / {e[up].median() * 1e4:6.1f} | fall {e[dn].mean() * 1e4:6.1f} / {e[dn].median() * 1e4:6.1f}"
              f" | beta {b[1] * 10 * 1e4:+6.2f} (t {b[1] / se:+5.1f}) | IS beta {np.polyfit(d[ok & IS], e[ok & IS], 1)[0] * 1e5:+6.2f}"
              f" OOS {np.polyfit(d[ok & ~IS], e[ok & ~IS], 1)[0] * 1e5:+6.2f}")

print("\n=== gate: bills in the worst IS trend bucket if its IS Sharpe < 0 (Sharpe IS -> gated | OOS -> gated, OOS days dropped) ===")
for name in ('bill 63d change', '10y 63d change', 'curve 10y-2y'):
    g = REG[name]
    print(f"\n  {name}")
    for c in E:
        e = E[c]; s = {b: shr(e[IS & (g == b)]) for b in g.cat.categories}
        b = min(s, key=lambda k: s[k] if s[k] == s[k] else 9)
        if not s[b] < 0:
            print(f"    {c[:26]:26s} no IS bucket below 0 (worst {b} {s[b]:.2f})"); continue
        eg = e.where(g != b, 0.)
        print(f"    {c[:26]:26s} skip {b:8s} IS {shr(e[IS]):5.2f} -> {shr(eg[IS]):5.2f} | OOS {shr(e[~IS]):5.2f} -> {shr(eg[~IS]):5.2f}, "
              f"ex best 10 {shr(e[~IS].drop(e[~IS].nlargest(10).index)):5.2f} -> {shr(eg[~IS].drop(eg[~IS].nlargest(10).index)):5.2f} ({((g == b) & ~IS).mean() / (~IS).mean():.0%} of OOS days)")

print("\n=== bill carry on the main mix, by year: total CAGR, bills alone, CAGR of the excess over bills, Sharpe on total vs excess ===")
e = E['MAIN MIX']
for y in sorted(set(ix.year)):
    m = ix.year == y
    print(f"  {y}: DTB3 {p.DTB3[m].mean():4.2f}%  total {cagr(e[m] + rf[m]):6.1%}  bills {cagr(rf[m]):5.1%}  excess {cagr(e[m]):6.1%}  Sharpe {shr(e[m] + rf[m]):4.2f} -> {shr(e[m]):4.2f}")
print(f"  all: Sharpe on total {shr(e + rf):.2f} -> on excess {shr(e):.2f}; IS {shr(e[IS] + rf[IS]):.2f} -> {shr(e[IS]):.2f}; OOS {shr(e[~IS] + rf[~IS]):.2f} -> {shr(e[~IS]):.2f}")
print(f"  mix scripts' bill series, sum by year: " + ", ".join(f"{y} {bill[ix.year == y].sum():+.2%}" for y in sorted(set(ix.year))))
