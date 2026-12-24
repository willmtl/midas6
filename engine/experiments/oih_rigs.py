# List 12 #52: OIH call spreads when the rig count rises faster than oil predicts. Weekly Baker Hughes files are blocked
# (rigcount.bakerhughes.com answers 403), so this uses EIA's monthly copy of the Baker Hughes US crude-oil rotary rig count
# (E_ERTRRO_XR0_NUS_C, land + offshore; land is ~95% of oil rigs). Excess rigs = 3-month log change of rigs minus the
# change predicted by an expanding past-only OLS on the 3- and 6-month-lagged 3-month WTI log changes (rigs follow oil
# with a lag). A month's average is known at month end (the weekly counts are public every Friday), so trade from the
# first session of the next month; hold 21 sessions in OIH. Long top tercile / short bottom tercile of the excess (past
# only). Controls: the raw 3m rig change, the 3m WTI change, and OIH unconditional. Output: engine/reports/oih_rigs.txt
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l12c.common import EXT, px, fwd, terc, report, at_session
rg = pd.read_excel(EXT / 'E_ERTRRO_XR0_NUS_C.xls', sheet_name='Data 1', header=2).iloc[:, :2].dropna()
rg = pd.Series(rg.iloc[:, 1].astype(float).values, pd.to_datetime(rg.iloc[:, 0]).dt.to_period('M').dt.to_timestamp())
wti = D.fred('DCOILWTICO').resample('MS').mean()
M = pd.DataFrame({'rig3': np.log(rg).diff(3), 'oil3': np.log(wti).diff(3)}).dropna()
M['l3'], M['l6'] = M.oil3.shift(3), M.oil3.shift(6)
M = M.dropna()
M['excess'] = np.nan
for i in range(60, len(M)):   # 5 years of history before the first fit
    h = M.iloc[:i]
    b = np.linalg.lstsq(np.c_[np.ones(len(h)), h.l3, h.l6], h.rig3, rcond=None)[0]
    M.iloc[i, M.columns.get_loc('excess')] = M.rig3.iloc[i] - b @ [1, M.l3.iloc[i], M.l6.iloc[i]]
P = px('OIH').dropna()
P = P[P.index >= '2012-01-01']   # VanEck OIH (2011-12 relaunch); the HOLDRS series before it is a different product
M = M[M.index >= '2011-11-01']
ent = at_session(M.index + pd.offsets.MonthBegin(1), P.index).dropna()
R = pd.DataFrame({'excess': terc(M.excess.dropna(), 60), 'rig3': terc(M.rig3, 60), 'oil3': terc(M.oil3, 60)}).reindex(ent.index)
R.index = ent.values
R['r'] = fwd(P, 21).reindex(R.index)
R = R.dropna(subset=['r'])
Mx = M.reindex(ent.index).set_axis(ent.values)
out = [f'months {len(R)} ({R.index[0]:%Y-%m}..{R.index[-1]:%Y-%m}); OIH 21-session median all months {R.r.median():+.2%}, win {(R.r > 0).mean():.0%}; '
       f'rank corr(excess, r) all {Mx.excess.reindex(R.index).rank().corr(R.r.rank()):+.2f}, '
       f'IS 2020-23 {Mx.excess["2020":"2023"].rank().corr(R.r["2020":"2023"].rank()):+.2f}, OOS {Mx.excess["2024":].rank().corr(R.r["2024":].rank()):+.2f}',
       'pnl per trade in bp, 21-session OIH hold']
out += report(R, ['excess', 'rig3', 'oil3'])
print('\n'.join(out)); open('engine/reports/oih_rigs.txt', 'w').write('\n'.join(out) + '\n')
