# Leveraged-ETF rebalance into the close: TQQQ/SQQQ/QLD/QID must buy (sell) QQQ exposure near 16:00 in the direction of
# the day's move, demand ~ sum L(L-1) x AUM x r. Test on QQQ first: day's move to 15:30 (vs prior close) r1, then the
# 15:30 -> 16:00 move signed by r1, by |r1| bucket. Raw Polygon 5m bars. Options only if it holds IS and OOS.
# Output: engine/reports/lev_etf_close.txt
import numpy as np, pandas as pd
import engine.data as D
from engine.experiments.l4.common import line
CAL = D.bars('QQQ').index
CAL = CAL[CAL >= '2017-01-03']
rows, prev = [], None
for d in CAL:
    try: b = D.bars_5m('QQQ', str(d.date()))
    except Exception: b = None
    if b is None or len(b) < 78: prev = None; continue   # half days and gaps skipped
    c, p1530, p1535 = b.close.iloc[-1], b.open.iloc[-6], b.open.iloc[-5]
    if prev is not None:
        rows.append(dict(d=d, r1=p1530 / prev - 1, last=c / p1530 - 1, last25=c / p1535 - 1))
    prev = c
R = pd.DataFrame(rows).set_index('d')
R['sig'] = np.sign(R.r1) * R['last'] * 1e4; R['sig25'] = np.sign(R.r1) * R.last25 * 1e4
out = [f"sessions {len(R)} {R.index[0].date()}..{R.index[-1].date()}; 15:30->16:00 QQQ move signed by the day's move to 15:30, bp"]
for lo, hi in ((0, .005), (.005, .01), (.01, .015), (.015, .02), (.02, .03), (.03, 1)):
    g = R[(R.r1.abs() >= lo) & (R.r1.abs() < hi)]
    out.append(line(f'|r1| {lo:.1%}-{hi:.1%} 15:30->close', g.sig))
    out.append(line(f'|r1| {lo:.1%}-{hi:.1%} 15:35->close', g.sig25))
out.append('demand scales with |r1|, so the effect should grow with |r1|; a 0DTE QQQ debit spread costs a few bp of spot')
print('\n'.join(out)); open('engine/reports/lev_etf_close.txt', 'w').write('\n'.join(out) + '\n')
