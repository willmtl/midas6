# SPY around buffer/defined-outcome reset dates, underlying first. Per-series flow/AUM history is not available, so this
# only tests the calendar: Innovator/FT Vest monthly series reset on the first session of the month, the big quarterly
# ones (and the JPM Hedged Equity collar, JHEQX) on quarter turns. Turn-of-month is itself a known effect, so the test
# is quarter-turn vs the other month-turns: SPY close-to-close by session offset around the last session of the month
# (day 0 = last session, +1 = first session of the new month = reset day). bp, SPY minus its 250d mean daily return.
# Output: engine/reports/buffer_etf_reset.txt
import pandas as pd
import engine.data as D
from engine.experiments.l4.common import line
s = D.bars('SPY', '2007-01-01').close
r = (s.pct_change() - s.pct_change().rolling(250).mean().shift(1)) * 1e4
cal = r.index
last = cal[pd.Series(cal.month, cal).ne(pd.Series(cal.month, cal).shift(-1)).values][:-1]
out = [f'SPY {cal[0].date()}..{cal[-1].date()}, month-ends {len(last)}; bp excess of 250d mean daily return']
for off in (-2, -1, 0, 1, 2, 3):
    v = pd.Series({d: r.iloc[cal.get_loc(d) + off] for d in last if cal.get_loc(d) + off < len(cal)}).dropna()
    q = v[[d.month in (3, 6, 9, 12) for d in v.index]]; o = v[[d.month not in (3, 6, 9, 12) for d in v.index]]
    out.append(line(f'day {off:+d} quarter-turn', q)); out.append(line(f'day {off:+d} other month-turn', o))
# window sum -1..+1 (the reset day and the two around it)
w = pd.Series({d: r.iloc[cal.get_loc(d) - 1: cal.get_loc(d) + 2].sum() for d in last if cal.get_loc(d) + 2 <= len(cal)}).dropna()
out.append(line('window -1..+1 quarter-turn', w[[d.month in (3, 6, 9, 12) for d in w.index]]))
out.append(line('window -1..+1 other month-turn', w[[d.month not in (3, 6, 9, 12) for d in w.index]]))
print('\n'.join(out)); open('engine/reports/buffer_etf_reset.txt', 'w').write('\n'.join(out) + '\n')
