# List 12 #57: nitrogen fertilizer selling prices vs natural gas feedstock, by producer cost exposure. Proxies (no paid
# Green Markets / urea FOB series on disk): BLS PPI nitrogenous fertilizer manufacturing (FRED PCU325311325311) and
# Henry Hub monthly spot (MHHNGSP). Margin = log PPI - 0.35 x log gas (gas is ~70-85% of cash cost at ~$3, shortcut:
# a fixed weight), 3-month change. A month's value is used from the first session on or after the 20th of the next
# month (PPI release lag; shortcut: fixed day). Past-only terciles: long top, short bottom; hold 21 sessions.
# Producers: CF (US gas, pure nitrogen), LXU (US gas, small), NTR (Canadian AECO gas, mostly potash), MOS (phosphate /
# potash, no nitrogen: placebo). Control: the PPI-only rule. Output: engine/reports/nitrogen_gas.txt
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l12c.common import px, terc, report, at_session
m = lambda s: D.fred(s).resample('MS').last()
ppi, gas = np.log(m('PCU325311325311')), np.log(m('MHHNGSP'))
X = pd.DataFrame({'margin': (ppi - .35 * gas).diff(3), 'ppi': ppi.diff(3), 'gas': -gas.diff(3)}).dropna()
out = []
for tks in (['CF'], ['LXU'], ['NTR'], ['MOS'], ['CF', 'LXU']):
    P = px(*tks).dropna()
    days = at_session(X.index + pd.DateOffset(months=1) + pd.Timedelta(days=19), P.index).set_axis(X.index).dropna()
    days = days[days.index + pd.DateOffset(months=1) >= P.index[0]]   # months before the stock's first bar
    R = pd.DataFrame({c: terc(X[c], 60) for c in X}, index=X.index).loc[days.index]
    pos = P.index.get_indexer(days.values)
    v = P.mean(1).values
    R['r'] = [v[k + 21] / v[k] - 1 if k + 21 < len(v) else np.nan for k in pos]
    R.index = days.values; R = R.dropna(subset=['r'])
    out.append(f'\n{"+".join(tks)}: months {len(R)} ({R.index[0]:%Y-%m}..{R.index[-1]:%Y-%m}); rank corr(margin chg, r) '
               f'IS 2020-23 {X.margin.loc[days.index].set_axis(days.values)["2020":"2023"].rank().corr(R.r["2020":"2023"].rank()):+.2f} '
               f'OOS {X.margin.loc[days.index].set_axis(days.values)["2024":].rank().corr(R.r["2024":].rank()):+.2f}')
    out += report(R, ['margin', 'ppi', 'gas'])
print('\n'.join(out)); open('engine/reports/nitrogen_gas.txt', 'w').write('\n'.join(out) + '\n')
