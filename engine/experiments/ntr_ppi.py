# List 12 #101: NTR on the nitrogen fertilizer PPI alone (side result of #57 nitrogen_gas.py: OOS +43 pt on 24 trades).
# Same rule: 3-month change in log PPI (FRED PCU325311325311), past-only terciles (60 months), long top / short bottom,
# 21 sessions. Robustness: return hedged with SPY, MOS (potash/phosphate peer) or CF (pure nitrogen); entry day after the
# month-end (20th as in #57, 28th, 20th one month later); the signal on peers. Fertilizer basket (NTR+MOS+CF, 2018+) and
# MOS+CF from 2005 (years the rule was never looked at), both minus SPY. NTR exists from 2018 (Agrium + PotashCorp).
# Output: engine/reports/ntr_ppi.txt
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l12c.common import px, terc, report, at_session
ppi = np.log(D.fred('PCU325311325311').resample('MS').last())
sig = terc(ppi.diff(3).dropna(), 60)
F = px('NTR', 'SPY', 'MOS', 'CF', 'LXU', 'XLB')
basket = lambda *t: (1 + F[list(t)].pct_change().mean(1)).cumprod()   # equal weight, rebalanced daily, names as they list
F['FERT'], F['MOS+CF'] = basket('NTR', 'MOS', 'CF'), basket('MOS', 'CF')
F.loc[F.index < F.NTR.first_valid_index(), 'FERT'] = np.nan           # 3-name basket only once NTR trades
P = F.dropna(subset=['NTR', 'SPY'])
out = []
def run(col, hedge, day, extra, P=P):
    p = P[[col] + ([hedge] if hedge else [])].dropna()
    days = at_session(sig.index + pd.DateOffset(months=1 + extra) + pd.Timedelta(days=day - 1), p.index).set_axis(sig.index).dropna()
    days = days[days.index + pd.DateOffset(months=1 + extra) >= p.index[0]]   # months before the first bar all snap to it
    pos = p.index.get_indexer(days.values); v = p.values
    r = [(v[k + 21, 0] / v[k, 0] - 1) - ((v[k + 21, 1] / v[k, 1] - 1) if hedge else 0) if k + 21 < len(v) else np.nan for k in pos]
    R = pd.DataFrame({'ppi': sig.loc[days.index].values, 'r': r}, index=days.values).dropna()
    return R
for lab, col, hedge, day, extra in (('NTR raw, day 20', 'NTR', None, 20, 0), ('NTR - SPY', 'NTR', 'SPY', 20, 0),
                                    ('NTR - XLB', 'NTR', 'XLB', 20, 0), ('NTR - MOS', 'NTR', 'MOS', 20, 0), ('NTR - CF', 'NTR', 'CF', 20, 0),
                                    ('NTR day 28', 'NTR', None, 28, 0), ('NTR one month later', 'NTR', None, 20, 1),
                                    ('MOS raw (2018+)', 'MOS', None, 20, 0), ('CF raw (2018+)', 'CF', None, 20, 0), ('XLB raw (2018+)', 'XLB', None, 20, 0),
                                    ('FERT (NTR+MOS+CF) raw', 'FERT', None, 20, 0), ('FERT - SPY', 'FERT', 'SPY', 20, 0),
                                    ('FERT - SPY, day 28', 'FERT', 'SPY', 28, 0), ('FERT - SPY, one month later', 'FERT', 'SPY', 20, 1),
                                    ('MOS+CF - SPY (2005+)', 'MOS+CF', 'SPY', 20, 0), ('MOS+CF - SPY (2005+), one month later', 'MOS+CF', 'SPY', 20, 1)):
    R = run(col, hedge, day, extra, F if col == 'MOS+CF' else P)
    out.append(f'\n{lab}: {len(R)} months {R.index[0]:%Y-%m}..{R.index[-1]:%Y-%m}')
    out += report(R, ['ppi'])
print('\n'.join(out)); open('engine/reports/ntr_ppi.txt', 'w').write('\n'.join(out) + '\n')
