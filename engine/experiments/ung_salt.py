# List 12 #53: does the salt-cavern part of the weekly EIA storage change add a UNG signal beyond the headline change?
# EIA weekly storage history by region (ir.eia.gov/ngs/ngshistory.xls, saved to engine/.cache/ext): South Central salt
# caverns are the fast-cycling, price-sensitive part of storage. Week ends Friday; the report comes out the following
# Thursday 10:30 ET (shortcut: week end + 6 days, holiday shifts ignored). Salt residual = salt change minus beta x total
# change (beta from the past 104 weeks), sign flipped so + = tighter (more withdrawn / less injected than usual).
# Headline tightness = -(total change minus the same ISO week's mean of the previous 5 years). Weather: no consensus or
# forecast-error series on disk; the release-day reaction already prices the headline surprise, so the test is the
# drift after the release close. UNG: reaction = Wed close -> Thu close, drift = Thu close -> +5 sessions.
# Rules: past-only terciles of each signal, long top (tight) / short bottom. Output: engine/reports/ung_salt.txt
import numpy as np, pandas as pd
from engine.experiments.l12c.common import EXT, px, terc, report, at_session
x = pd.read_excel(EXT / 'ngshistory.xls', sheet_name='html_report_history', header=None)
x = x[pd.to_datetime(x[0], errors='coerce').notna()].copy()
x.index = pd.to_datetime(x[0]); x = x[[2, 3, 4, 5, 6, 7, 8, 9]].astype(float)
x.columns = ['east', 'midwest', 'mountain', 'pacific', 'south', 'salt', 'nonsalt', 'total']
d = x.diff().dropna()
beta = pd.Series([np.nan] * len(d), d.index)
for i in range(104, len(d)):
    h = d.iloc[i - 104:i]; beta.iloc[i] = np.polyfit(h.total, h.salt, 1)[0]
d['salt_res'] = -(d.salt - beta * d.total)
wk = d.index.isocalendar().week.values
d['head'] = -(d.total - pd.Series([d.total[(wk == w) & (d.index < t) & (d.index >= t - pd.Timedelta(days=5 * 366))].mean()
                                     for t, w in zip(d.index, wk)], d.index))
P = px('UNG').dropna()
rel = at_session(d.index + pd.Timedelta(days=6), P.index)
d['rel'] = rel.values; d = d.dropna(subset=['rel', 'salt_res'])
pos = P.index.get_indexer(d.rel)
c = P.UNG.values
d['react'] = [c[k] / c[k - 1] - 1 for k in pos]
d['r'] = [c[k + 5] / c[k] - 1 if k + 5 < len(c) else np.nan for k in pos]
d = d.set_index('rel')
R = pd.DataFrame({'salt_res': terc(d.salt_res, 52), 'head': terc(d['head'], 52), 'r': d.r})
R['salt_with_head'] = np.where((R.salt_res == R['head']) & (R.salt_res != 0), R.salt_res, 0)   # both agree
ok = d.r.notna()
# salt residual vs drift after removing the headline and the release-day reaction (rank OLS residuals)
from numpy.linalg import lstsq
Z = d[ok][['head', 'react']].rank().assign(k=1).values
res = lambda v: v - Z @ lstsq(Z, v, rcond=None)[0]
pc = lambda m: np.corrcoef(res(d[ok].salt_res.rank().values[m]) if False else 0, 0)
part = {}
for lab, a, b in (('pre20', '1900', '2020'), ('IS 2020-23', '2020', '2024'), ('OOS 2024+', '2024', '2100')):
    g = d[ok][(d[ok].index >= a) & (d[ok].index < b)]
    Zg = g[['head', 'react']].rank().assign(k=1).values
    rr = lambda v: v - Zg @ lstsq(Zg, v, rcond=None)[0]
    part[lab] = (np.corrcoef(rr(g.salt_res.rank().values), rr(g.r.rank().values))[0, 1], len(g),
                 g.salt_res.rank().corr(g.react.rank()))
out = [f'weeks {len(d)} ({d.index[0]:%Y-%m}..{d.index[-1]:%Y-%m}); UNG 5-session drift after the release close; salt share beta now {beta.iloc[-1]:.2f}',
       'partial rank corr(salt residual, drift | headline, release-day reaction); and rank corr(salt residual, release-day reaction):']
out += [f'   {k:10s} n {n:3d} partial {p:+.2f} | same-day reaction corr {q:+.2f}' for k, (p, n, q) in part.items()]
out += ['pnl per trade in bp, long tight / short loose, 5-session hold']
out += report(R, ['salt_res', 'head', 'salt_with_head'])
print('\n'.join(out)); open('engine/reports/ung_salt.txt', 'w').write('\n'.join(out) + '\n')
