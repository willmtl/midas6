# List 12 #58: weekly grain export inspections vs their seasonal norm as a signal for grain ETFs. USDA FGIS export grain
# certificate data (fgisonline.ams.usda.gov ExportGrainReport/CY<year>.csv, 2014-2026, saved to engine/.cache/ext), summed
# to metric tons per grain per inspection week (column "Thursday" = week ending). Shortcut: these yearly files are the
# current state (late certificates added to their week), not the number printed on the Monday; small revisions.
# The USDA report is out Monday 11:00 ET after the Thursday week end -> first session on or after week end + 4 days.
# Surprise = log(week's tons / mean of the same ISO week (+-1 week) over the previous 3 years). Rules: past-only terciles
# (104 weeks) of the surprise and of its 4-week sum; long the grain ETF when exports run hot, short when cold. Returns:
# reaction = prior close -> report-day close; drift = report-day close -> +5 sessions (what can be traded after the
# report). Instruments: CORN, SOYB, WEAT ETFs (front-futures rolls); CME grain options are not on disk.
# Not done: the WASDE export projection pace (needs the projection per report; see wasde_corn_soy.py for the archive).
# Output: engine/reports/grain_inspections.txt
import numpy as np, pandas as pd
from engine.experiments.l12c.common import EXT, px, terc, report, at_session, line
fr = []
for y in range(2014, 2027):
    g = pd.read_csv(EXT / f'fgis_CY{y}.csv', usecols=['Thursday', 'Grain', 'Metric Ton'], encoding='latin1')
    fr.append(g)
g = pd.concat(fr)
g['wk'] = pd.to_datetime(g.Thursday.astype(str), format='%Y%m%d', errors='coerce')
g['Grain'] = g.Grain.str.strip()
W = g.dropna(subset=['wk']).groupby(['wk', 'Grain'])['Metric Ton'].sum().unstack()
out = []
for grain, tk in (('CORN', 'CORN'), ('SOYBEANS', 'SOYB'), ('WHEAT', 'WEAT')):
    s = W[grain].fillna(0)
    s = s[s.index <= pd.Timestamp('2026-12-17')]
    iso = s.index.isocalendar().week.astype(int).values
    base = []
    for t, w in zip(s.index, iso):
        m = (s.index < t - pd.Timedelta(days=200)) & (s.index >= t - pd.Timedelta(days=3 * 366 + 200)) & (np.abs(iso - w) <= 1)
        base.append(s[m].mean() if m.sum() >= 6 else np.nan)
    sur = np.log((s + 1) / (pd.Series(base, s.index) + 1))
    P = px(tk).dropna()
    rel = at_session(s.index + pd.Timedelta(days=4), P.index).set_axis(s.index)
    d = pd.DataFrame({'sur': sur, 'sur4': sur.rolling(4).sum(), 'rel': rel}).dropna()
    d = d[d.rel > P.index[0]]
    pos = P.index.get_indexer(d.rel); c = P[tk].values
    d['react'] = [c[k] / c[k - 1] - 1 for k in pos]
    d['r'] = [c[k + 5] / c[k] - 1 if k + 5 < len(c) else np.nan for k in pos]
    d = d.set_index('rel')
    R = pd.DataFrame({'surprise': terc(d.sur, 104), 'surprise_4wk': terc(d.sur4, 104), 'r': d.r, 'react': d.react})
    ok = d.r.notna()
    out.append(f'\n{grain} via {tk}: weeks {len(d)} ({d.index[0]:%Y-%m}..{d.index[-1]:%Y-%m}); rank corr(surprise, report-day reaction) '
               + ' '.join(f'{lab} {d.sur[a:b].rank().corr(d.react[a:b].rank()):+.2f}' for lab, a, b in (('pre20', '2000', '2019'), ('IS', '2020', '2023'), ('OOS', '2024', '2030')))
               + ' | (surprise, 5d drift) '
               + ' '.join(f'{lab} {d.sur[ok][a:b].rank().corr(d.r[ok][a:b].rank()):+.2f}' for lab, a, b in (('pre20', '2000', '2019'), ('IS', '2020', '2023'), ('OOS', '2024', '2030'))))
    out.append(line('report-day reaction, hot-cold', (R.surprise * R.react * 1e4)[R.surprise != 0]))
    out += report(R, ['surprise', 'surprise_4wk'])
print('\n'.join(out)); open('engine/reports/grain_inspections.txt', 'w').write('\n'.join(out) + '\n')
