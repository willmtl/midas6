# TLT after MBS duration extends (List 9 #9). No free MBS effective-duration series (Bloomberg/ICE index data; FRED is
# also unreachable from here), so the proxy is MBB's empirical rate beta: rolling 60-session regression of MBB daily
# returns on IEF's. Extension = the beta rises while yields rise (MBB falls less than it should at first, then more).
# Yield trigger: IEF 20-session return <= -2 sd of its trailing 250-session 20d returns (yields up sharply).
# MBS trigger: yield trigger AND the MBB beta up >= 0.10 over the same 20 sessions. One event per 21 sessions.
# Forward TLT 5/21/42 sessions (raw, not minus SPY): extension should mean more TLT downside (convexity selling).
# Output: engine/reports/tlt_mbs_extension.txt
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.list9.ev import tails
px = pd.concat({t: D.bars(t, start='2010-01-01').close for t in ('MBB', 'IEF', 'TLT')}, axis=1).dropna()
r = px.pct_change()
beta = r.MBB.rolling(60).cov(r.IEF) / r.IEF.rolling(60).var()
m20 = px.IEF.pct_change(20); z = m20 / m20.rolling(250).std()
dbeta = beta.diff(20)
def events(mask):
    out, last = [], -99
    for i in np.where(mask.fillna(False).values)[0]:
        if i - last > 21: out.append(i); last = i
    return out
fw = lambda i, h: px.TLT.iloc[i + h] / px.TLT.iloc[i + 1] - 1 if i + h < len(px) else np.nan   # entry next close
E = {'yield only': events(z <= -2), 'yield + MBB beta up >= .10': events((z <= -2) & (dbeta >= .10)),
     'yield + MBB beta down/flat': events((z <= -2) & (dbeta < .10))}
out = [f'MBB/IEF/TLT {px.index[0].date()}..{px.index[-1].date()}; MBB beta to IEF median {beta.median():.2f} '
       f'(p10 {beta.quantile(.1):.2f} p90 {beta.quantile(.9):.2f})']
for k, ix in E.items():
    out.append(f'\n== {k}: {len(ix)} events: ' + ' '.join(f'{px.index[i]:%y%m%d}' for i in ix))
    for h in (5, 21, 42):
        v = pd.Series({px.index[i]: fw(i, h) for i in ix})
        out.append('  ' + tails(v, f'{h:2d}d all') + ' || ' + tails(v[v.index < '2024'], 'IS') + ' || ' + tails(v[v.index >= '2024'], 'OOS'))
base = pd.Series({px.index[i]: fw(i, 21) for i in range(260, len(px) - 22)})
out.append('\nbaseline TLT 21d, every day: ' + tails(base, 'all'))
print('\n'.join(out)); open('engine/reports/tlt_mbs_extension.txt', 'w').write('\n'.join(out) + '\n')
