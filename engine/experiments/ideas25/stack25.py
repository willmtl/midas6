"""Ideas 13, 14, 15 and the calendar gates (5-9, 11, 12, 16, 17, 19, 22) on the live stack itself, from the namespace dump
engine/.cache/ideas25_legs.pkl (ideas25/leg_dump.py = stack_iter_check). Legs as daily returns on stack equity:
wheel = e.pct_change(), held-shares put spread pA, weekly double calendar 3 x D0, monthly 2/8% put spread take 4x;
residual = assignment booking + margin drag + anything else in the G curve.
  /tmp/run.sh engine/experiments/ideas25/stack25.py"""
import pickle, sys; sys.path.insert(0, 'engine/experiments/ideas25')
from _h import *
K = pickle.load(open(f'{C}/ideas25_legs.pkl', 'rb'))
G, V, e, pA, D0 = K['G'], K['V'], K['e'], K['pA'], K['D0']
dd = lambda q: (q / q.cummax() - 1).min()
def fs(r):
    q = (1 + r).cumprod(); y = len(r) / 252
    return f'{(q.iloc[-1] ** (1 / y) - 1) * 100:6.2f}/{r.mean() / r.std() * 252 ** .5:5.2f}/{dd(q) * 100:7.2f}'
def st(r, lbl):
    m = r.groupby(r.index.to_period('M')).sum(); top2 = m.nlargest(2).index
    r2 = r[~r.index.to_period('M').isin(top2)]
    return f'{lbl:40s} all {fs(r)} | IS {fs(r[r.index <= IS_END])} | OOS {fs(r[r.index > IS_END])} | w/o top-2 months Shp {r2.mean() / r2.std() * 252 ** .5:5.2f}'
out = ['G curves (CAGR/Sharpe/maxDD, daily):'] + [f'  {nm:38s} {fs(g.pct_change().dropna())}' for nm, g in G.items()]
nm = next(n for n in G if 'take 4x' in n and 'held' not in n)
r = G[nm].pct_change().fillna(0)
e0 = e.shift(1).bfill()
L = pd.DataFrame({'wheel': e.pct_change().fillna(0), 'held put spread': pA.diff().fillna(0) / e0,
                  'calendar 3x': 3 * D0.diff().fillna(0) / e0, 'monthly put spread': (V['A+3D ' + nm.split('A+3D ')[-1]] - pA - 3 * D0).diff().fillna(0) / e0})
L = L.reindex(r.index).fillna(0)
L['residual'] = r - L.sum(1)
out += [f'\nlive stack = G[{nm!r}]', st(r, 'stack (base)')]

# 14 leg correlation and drawdown attribution
w = L.groupby(L.index.to_period('W-FRI')).sum(); ws = w.sum(1)
bad = ws <= ws.quantile(0.1)
out.append('\n== 14 leg correlation (weekly), all weeks vs worst-10% stack weeks; leg share of stack P&L')
for lbl, m in (('all weeks', ws == ws), ('worst 10% weeks', bad)):
    c = w[m].drop(columns='residual').corr()
    out.append(f'  {lbl}: ' + ', '.join(f'{a}~{b} {c.loc[a, b]:+.2f}' for i, a in enumerate(c) for b in c.columns[i + 1:]))
out.append('  leg sum all / worst-10% weeks: ' + ', '.join(f'{k} {w[k].sum()*100:+.1f}% / {w[k][bad].sum()*100:+.1f}%' for k in w))
q = (1 + r).cumprod(); ddn = q / q.cummax() - 1
eps, i = [], 0
while i < len(ddn):
    if ddn.iloc[i] < -0.03:
        j = i
        while j < len(ddn) and ddn.iloc[j] < 0: j += 1
        a = ddn.index[q.index.get_loc(q.iloc[:i].idxmax())]; tr = ddn.iloc[i:j].idxmin()
        eps.append((a, tr, ddn.iloc[i:j].min())); i = j
    i += 1
out.append('  drawdowns < -3% (peak -> trough): leg returns over the window')
for a, b, v in sorted(eps, key=lambda x: x[2])[:8]:
    s = L[(L.index > a) & (L.index <= b)].sum()
    out.append(f'    {a:%Y-%m-%d}..{b:%Y-%m-%d} {v*100:+6.2f}%: ' + ', '.join(f'{k} {s[k]*100:+.2f}' for k in s.index))

# 13 half-Kelly per leg, trailing 504 sessions, refreshed monthly, multiplier capped [0, 2] (1 = current size)
out.append('\n== 13 half-Kelly multiplier per leg (trailing 2y daily mu/var x 0.5, cap 0..2, set at each month start, lagged)')
legs = ['wheel', 'held put spread', 'calendar 3x', 'monthly put spread']
mu, va = L[legs].rolling(504).mean(), L[legs].rolling(504).var()
M = (0.5 * mu / va).clip(0, 2).shift(1)
M = M.groupby(M.index.to_period('M')).transform('first')
ok = M.notna().all(1)
rk = (M[ok] * L.loc[ok, legs]).sum(1) + L.loc[ok, 'residual']
out.append(st(r[ok], f'base, same window from {ok.idxmax():%Y-%m}'))
out.append(st(rk, 'half-Kelly per leg'))
out.append('  multiplier mean: ' + ', '.join(f'{k} {M[ok][k].mean():.2f} (min {M[ok][k].min():.2f})' for k in legs))
rh = (M[ok].clip(upper=1.5) * L.loc[ok, legs]).sum(1) + L.loc[ok, 'residual']
out.append(st(rh, 'half-Kelly per leg, cap 1.5'))

# 15 Moreira-Muir volatility-managed stack: scale = target / trailing 21d vol (lagged), target = IS median trailing vol, cap 2
out.append('\n== 15 volatility-managed stack (scale whole stack by target vol / trailing 21-session vol, lagged a day)')
rv = r.rolling(21).std().shift(1)
for cap in (1.5, 2.0):
    sc = (rv[rv.index <= IS_END].median() / rv).clip(upper=cap).fillna(1)
    out.append(st(sc * r, f'vol-managed cap {cap}') + f' | mean scale {sc.mean():.2f}')
    sn = sc / sc.mean()
    out.append(st(sn * r, f'  same, normalised to mean scale 1'))

# calendar gates on the live calendar: skip the calendar for the week after a Friday entry in the IS-worst tercile
f = pd.read_parquet(f'{C}/ideas25_feats.parquet')
cal = L['calendar 3x']
key = pd.Series(cal.index - pd.offsets.Week(weekday=4), cal.index)          # entry Friday strictly before each day
cw = cal.groupby(key.values).sum()
out.append('\n== calendar gates on the live calendar (3x weekly double calendar): week P&L (% equity) by entry-Friday feature tercile, IS cuts')
out.append(f'  calendar weeks n {len(cw)} | IS sum {cw[cw.index <= IS_END].sum()*100:+.1f}% OOS sum {cw[cw.index > IS_END].sum()*100:+.1f}%')
def flags():
    third = lambda x: x.weekday() == 4 and 15 <= x.day <= 21
    nx = pd.Series(cw.index + pd.Timedelta(days=7), cw.index)
    yield 'witching week (19)', nx.map(lambda x: third(x) and x.month in (3, 6, 9, 12)).astype(float)
    TOP = ['AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'AVGO', 'TSLA']
    E = {t: pd.to_datetime(data.earnings(t)['report_date']).dropna().unique() for t in TOP}
    yield 'top-8 earnings reports in week (22)', pd.Series([sum(((E[t] > d) & (E[t] <= d + pd.Timedelta(days=7))).any() for t in TOP) for d in cw.index], cw.index).astype(float)
feats = [(c, f[c].reindex(cw.index, method='ffill')) for c in ('vrp', 'iv_garch', 'hmm_hi', 'cusum', 'volvol', 'dskew', 'semi', 'turb_pct', 'ar_shift')]
for lbl, x in feats + list(flags()):
    xi = x[x.index <= IS_END].dropna()
    q1, q2 = xi.quantile([1 / 3, 2 / 3])
    b = pd.Series(np.where(x.isna(), -1, np.where(x <= q1, 0, np.where(x <= q2, 1, 2))), x.index)
    if q1 == q2:
        b = pd.Series(np.where(x.isna(), -1, np.where(x <= q1, 0, 2)), x.index)
    row = []
    for per, m in (('IS', cw.index <= IS_END), ('OOS', cw.index > IS_END)):
        row.append(per + ' ' + ' '.join(f'b{k}: n {((b == k) & m).sum():3d} sum {cw[(b == k) & m].sum()*100:+5.1f}% worst {cw[(b == k) & m].min()*100 if ((b == k) & m).any() else 0:+.2f}' for k in (0, 1, 2)))
    wb = min((0, 1, 2), key=lambda k: cw[(b == k) & (cw.index <= IS_END)].sum() if ((b == k) & (cw.index <= IS_END)).any() else 9)
    skipd = cal[key.map(b).values == wb]
    rg = r.copy(); rg.loc[skipd.index] -= skipd
    out.append(f'  {lbl} [cuts {q1:.3g}/{q2:.3g}]\n    ' + '\n    '.join(row) + f'\n    {st(rg, f"stack, calendar skipped in b{wb}")}')
report('stack25', out)
