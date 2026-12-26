"""When to hold growth, cyclical or safety sectors (user 2026-12-26: "i need a way to know when to buy growth, when to buy
cyclical and when to buy safety"). Standalone monthly allocation, 2006-2026 (sector bars cached from 2005), sector SPDRs with dividends.
  growth = XLK + XLY, cyclical = XLF + XLI + XLE + XLB, safety = XLP + XLV + XLU (equal weight inside a group)
Signal read at month-end close, held the next month, 5 bp per unit switched. Rules:
  cycle      textbook business cycle from FRED: safety when unemployment 3m avg >= its 12m low + 0.3 (Sahm-style, data lagged
             one month) or the 10y-3m curve is inverted; cyclical when the curve is steeper than 1.5; growth otherwise
  trend      SPY above its 10-month average: growth, else safety
  momentum   the group with the best 6-month (or 12-month) total return
  dual       momentum group while SPY above its 10-month average, else safety
  classic    goal_rotation gauges on 200d means: safety if XLY/XLP and HYG/IEF both weak (HYG from 2007; before, XLY/XLP alone),
             cyclical if IWM/QQQ strong, else growth
Checks: vs SPY and equal weight of the three groups, 2006-2015 / 2016-2026, ex best 10 months, by year, whether the chosen
group beat the other two next month, circular-shift placebo.
Usage: python -W ignore engine/experiments/rotation_timing.py > engine/reports/rotation_timing.txt"""
import glob
import numpy as np, pandas as pd
import engine.data as D_


def px(tk):  # longest cached daily bar file, no refetch
    fs = sorted(glob.glob(f'engine/.cache/bars/{tk}_*.parquet'), key=lambda p: p.rsplit('_', 1)[1])[::-1]
    f = max(fs, key=lambda p: -pd.read_parquet(p, columns=['adj_close']).index.min().value)  # earliest data, newest file on ties
    b = pd.read_parquet(f); c = b.adj_close.astype(float); c.index = pd.to_datetime(c.index).normalize()
    dv = D_.dividends(tk); d = pd.Series(0., c.index)
    if len(dv): d = dv.groupby(pd.to_datetime(dv['ex_dividend_date']))['cash_amount'].sum().reindex(c.index).fillna(0)
    return c, (c + d) / c.shift(1) - 1


def fred(sid):
    v = pd.read_parquet(sorted(glob.glob(f'engine/.cache/fred/{sid}_*.parquet'))[-1])
    return (v.set_index(pd.to_datetime(v['date']))['value'] if 'date' in v else v.iloc[:, 0]).astype(float)


GR = {'growth': ['XLK', 'XLY'], 'cyclical': ['XLF', 'XLI', 'XLE', 'XLB'], 'safety': ['XLP', 'XLV', 'XLU']}
C, R = {}, {}
for tk in sum(GR.values(), []) + ['SPY', 'HYG', 'IEF', 'IWM', 'QQQ']: C[tk], R[tk] = px(tk)
R, C = pd.DataFrame(R), pd.DataFrame(C)
s0 = R[sum(GR.values(), [])].dropna().index[0]; R, C = R.loc[s0:], C.loc[s0:]                # sector bars cached from 2005 only
M = (1 + R.fillna(0)).resample('ME').prod() - 1                                         # monthly total returns
G = pd.DataFrame({g: M[t].mean(1) for g, t in GR.items()})
bill = (fred('DTB3') / 100 / 12).resample('ME').last().reindex(M.index).ffill()
CM = C.resample('ME').last()

# signals at month-end t, applied to month t+1
unr = fred('UNRATE').resample('ME').last().shift(1)                                    # released ~1 month later
sahm = (unr.rolling(3).mean() >= unr.rolling(12).min() + .3).reindex(M.index).ffill()
curve = fred('T10Y3M').resample('ME').last().reindex(M.index).ffill()
cyc_rule = pd.Series(np.where(sahm | (curve < 0), 'safety', np.where(curve > 1.5, 'cyclical', 'growth')), M.index)
up = CM.SPY > CM.SPY.rolling(10).mean()
trend = pd.Series(np.where(up, 'growth', 'safety'), M.index)
mom = lambda n: ((1 + G).rolling(n).apply(np.prod, raw=True) - 1).fillna(0).idxmax(1)
dual = pd.Series(np.where(up, mom(6), 'safety'), M.index)
wk = lambda a, b: (C[a] / C[b] < (C[a] / C[b]).rolling(200).mean()).resample('ME').last()
hy = wk('HYG', 'IEF').where(C.HYG.resample('ME').last().notna())
safe_c = (wk('XLY', 'XLP') & hy.fillna(True).astype(bool))
classic = pd.Series(np.where(safe_c, 'safety', np.where(~wk('IWM', 'QQQ'), 'cyclical', 'growth')), M.index)
RULES = {'cycle': cyc_rule, 'trend': trend, 'momentum 6m': mom(6), 'momentum 12m': mom(12), 'dual': dual, 'classic': classic}

st = M.index >= M.index[12]                                                           # 12m warm-up for every rule
ann = lambda r: (1 + r).prod() ** (12 / len(r)) - 1
sh = lambda r, b: (r - b).mean() / (r - b).std() * 12 ** .5
mdd = lambda r: ((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min()


def run(sig):
    s = sig.shift(1).reindex(M.index)
    r = pd.Series([G.at[d, s[d]] if isinstance(s[d], str) and s[d] in G else 0. for d in M.index], M.index)
    sw = (s != s.shift(1)).astype(float); return r - sw * 2 * 5e-4 * (s.shift(1).notna()), s   # sell one group, buy another


def line(lbl, r, b):
    a, z = r[st], b[st]; p1, p2 = a.index < '2016-01-01', a.index >= '2016-01-01'
    x10 = a.drop(a.nlargest(10).index); y = z.drop(a.nlargest(10).index)
    print(f"{lbl:14s} {ann(a):6.1%} {sh(a, z):5.2f} {mdd(a):7.1%} | 2006-2015 {ann(a[p1]):6.1%} {sh(a[p1], z[p1]):5.2f} | "
          f"2016-2026 {ann(a[p2]):6.1%} {sh(a[p2], z[p2]):5.2f} | ex best 10 mo {ann(x10):6.1%} {sh(x10, y):5.2f}")


print(f"months {st.sum()} ({M.index[st][0]:%Y-%m} to {M.index[-1]:%Y-%m})")
print("rule           CAGR  Sharpe  maxDD  | first half          | second half         | ex best 10 months")
line('SPY', M.SPY, bill); line('equal 3 groups', G.mean(1), bill)
for g in G: line(f'always {g}', G[g], bill)
out = {}
for n, sg in RULES.items():
    r, s = run(sg); out[n] = (r, s); line(n, r, bill)

print("\nwhich group each rule held (share of months) and whether it beat the other two that month (chance = 33%)")
best = G.idxmax(1)
for n, (r, s) in out.items():
    s2 = s[st]; hit = (s2 == best[st]).mean()
    print(f"  {n:13s} " + " ".join(f"{g} {np.mean(s2 == g):4.0%}" for g in G) + f" | picked the best group {hit:4.0%}")

print("\nnext-month return of each group by the rule's call (mean / median, % months): does the call pick the winner?")
for n, (r, s) in out.items():
    for ph in G:
        m = (s == ph) & st
        if m.sum() > 5:
            print(f"  {n:13s} says {ph:8s} n {m.sum():3d} | " + " | ".join(f"{g} {G[g][m].mean():+5.1%}/{G[g][m].median():+5.1%}" for g in G))

print("\nby year return: SPY, equal, " + ", ".join(out))
for y in range(2006, M.index[-1].year + 1):
    m = (M.index.year == y)
    print(f"  {y} SPY {ann(M.SPY[m]) if m.sum() == 12 else (1 + M.SPY[m]).prod() - 1:+6.1%} equal {(1 + G.mean(1)[m]).prod() - 1:+6.1%} | "
          + " ".join(f"{n} {(1 + r[m]).prod() - 1:+6.1%}" for n, (r, _) in out.items()))

print("\ncircular-shift placebo: Sharpe of each rule vs 500 shifts of its own calls (p = share of shifts at least as good)")
rng = np.random.default_rng(0)
for n, (r, s) in out.items():
    s0 = s[st].to_numpy(); g = G[st].to_numpy(); col = {k: i for i, k in enumerate(G)}; b = bill[st].to_numpy()
    f = lambda ss: (lambda x: (x - b).mean() / (x - b).std() * 12 ** .5)(np.array([g[i, col[v]] if v in col else 0 for i, v in enumerate(ss)]))
    real = f(s0); sims = [f(np.roll(s0, rng.integers(12, len(s0) - 12))) for _ in range(500)]
    print(f"  {n:13s} Sharpe {real:5.2f} | shifts median {np.median(sims):5.2f} | p {np.mean(np.array(sims) >= real):.3f}")
