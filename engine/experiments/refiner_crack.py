# List 12 #51: VLO/MPC on refinery margins vs a crude-price or XLE signal. Margin = NY Harbor 3-2-1 crack from FRED daily
# spot (EIA): (2 x gasoline DGASNYH + 1 x heating oil DHOILNYH) x 42 / 3 - WTI DCOILWTICO, $/bbl. EIA posts the daily
# spots with up to a week's delay, so a signal on day d is traded from the close 5 sessions later. Weekly signals (every
# 5th session), 20-session change of the crack, past-only terciles (long top, short bottom); hold 21 sessions,
# equal-weight VLO+MPC. Controls: same rule on the 20-session WTI change and on XLE's own 20-session return; and the
# refiners hedged with XLE (VLO+MPC minus XLE) under the crack rule. Output: engine/reports/refiner_crack.txt
import pandas as pd
import engine.data as D
from engine.experiments.l12c.common import px, fwd, terc, report
f = lambda s: D.fred(s)
crack = (2 * f('DGASNYH') + f('DHOILNYH')) * 42 / 3 - f('DCOILWTICO')
P = px('VLO', 'MPC', 'XLE').dropna()
idx = P.index[::5]
X = pd.DataFrame({'crack': crack.reindex(P.index).ffill().diff(20), 'wti': f('DCOILWTICO').reindex(P.index).ffill().pct_change(20),
                  'xle': P.XLE.pct_change(20)}).loc[idx]
R = pd.DataFrame({c: terc(X[c], 100) for c in X}, index=idx)
R['r'] = fwd(P[['VLO', 'MPC']], 21, lag=5).loc[idx]
R['h'] = (fwd(P[['VLO', 'MPC']], 21, lag=5) - fwd(P[['XLE']], 21, lag=5)).loc[idx]
R['crack_hedged'] = R.crack
ok = R.r.notna()
rc = lambda a, b: X.crack[ok][a:b].rank().corr(R.r[ok][a:b].rank())
out = [f'weekly signals {len(R)} ({idx[0]:%Y-%m}..{idx[-1]:%Y-%m}); crack now {crack.dropna().iloc[-1]:.1f} $/bbl; '
       f'rank corr(crack 20d chg, refiner fwd 21d) pre-2020 {rc(None, "2019"):+.2f}, IS 2020-23 {rc("2020", "2023"):+.2f}, OOS {rc("2024", None):+.2f}',
       'pnl per trade in bp (line: mean/median per segment), 21-session hold, a signal every 5 sessions (overlapping)']
out += report(R, ['crack', 'wti', 'xle'])
out += report(R, ['crack_hedged'], 'h')
print('\n'.join(out)); open('engine/reports/refiner_crack.txt', 'w').write('\n'.join(out) + '\n')
