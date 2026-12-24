# List 12 #54: COMEX vs LME copper gap: does it close through a move FCX or a COMEX-linked instrument can capture?
# COMEX: front HG future daily settle (Yahoo chart API HG=F, $/lb, saved to engine/.cache/ext/yahoo_HGF.json). LME: no
# daily LME history on disk or free (LME data is licensed), so the IMF monthly average of LME cash (FRED PCOPPUSDM, $/t)
# is the only LME side: the gap is monthly, COMEX monthly average x 2204.62 / LME monthly average - 1. Both are $ per
# metric unit, so no FX; the HG front month rolls (shortcut: front contract average, no month matching). The IMF figure
# is published early the next month: the signal is used from the 10th of the next month. Questions: (1) does the gap
# mean-revert month to month, and through which leg (next-month change of COMEX vs LME average); (2) past-only gap
# terciles -> short COMEX-linked (CPER, FCX) when COMEX is rich, long when cheap, 21-session hold.
# Output: engine/reports/copper_comex_lme.txt
import json, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l12c.common import EXT, px, terc, report, at_session
j = json.load(open(EXT / 'yahoo_HGF.json'))['chart']['result'][0]
hg = pd.Series(j['indicators']['quote'][0]['close'], pd.to_datetime(j['timestamp'], unit='s').normalize()).dropna()
lme = D.fred('PCOPPUSDM').resample('MS').last()
M = pd.DataFrame({'hg': hg.resample('MS').mean() * 2204.62, 'lme': lme}).dropna()
M['gap'] = M.hg / M.lme - 1
M['d_hg'], M['d_lme'] = np.log(M.hg).diff().shift(-1), np.log(M.lme).diff().shift(-1)
M['d_gap'] = M.gap.diff().shift(-1)
out = [f'months {len(M)} ({M.index[0]:%Y-%m}..{M.index[-1]:%Y-%m}); gap median {M.gap.median():+.2%}, p10 {M.gap.quantile(.1):+.2%}, '
       f'p90 {M.gap.quantile(.9):+.2%}, max {M.gap.max():+.2%} ({M.gap.idxmax():%Y-%m}), now {M.gap.iloc[-1]:+.2%}']
for lab, a, b in (('pre20', '1900', '2020'), ('IS 2020-23', '2020', '2024'), ('OOS 2024+', '2024', '2100')):
    g = M[a:str(int(b) - 1)].dropna()
    hi = g.gap >= M.gap.quantile(.8)
    out.append(f'  {lab:10s} n {len(g):3d} corr(gap, next d_gap) {g.gap.corr(g.d_gap):+.2f} | corr(gap, next COMEX chg) {g.gap.corr(g.d_hg):+.2f} '
               f'corr(gap, next LME chg) {g.gap.corr(g.d_lme):+.2f} | top-quintile gap months {hi.sum()}: next COMEX {g.d_hg[hi].median():+.2%} LME {g.d_lme[hi].median():+.2%}')
out.append('pnl per trade in bp, short COMEX-linked when COMEX rich (top third), long when cheap, 21 sessions')
X = pd.DataFrame({'gap': -terc(M.gap, 36)})
for tks in (['CPER'], ['FCX']):
    P = px(*tks).dropna()
    days = at_session(X.index + pd.DateOffset(months=1) + pd.Timedelta(days=9), P.index).set_axis(X.index).dropna()
    days = days[days.index + pd.DateOffset(months=1) >= P.index[0]]
    R = X.loc[days.index].copy()
    pos = P.index.get_indexer(days.values); v = P.mean(1).values
    R['r'] = [v[k + 21] / v[k] - 1 if k + 21 < len(v) else np.nan for k in pos]
    R.index = days.values; R = R.dropna()
    out.append(f'{tks[0]}:'); out += report(R, ['gap'])
print('\n'.join(out)); open('engine/reports/copper_comex_lme.txt', 'w').write('\n'.join(out) + '\n')
