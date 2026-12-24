# Does the 50d average stall the bounce? Scanner BUY signals since 1999, next open, 21 sessions, no stop.
import sys; sys.path.insert(0, '.')
import numpy as np, pandas as pd, yfinance as yf
from swing_scanner import ST, scan
px = yf.download(ST, period="max", auto_adjust=True, progress=False, group_by="ticker")
rows = []
for t in ST:
    b = px[t].dropna(); b = b[b.index >= '1998-01-01']
    if len(b) < 300: continue
    o, h, c = b.Open.values, b.High.values, b.Close.values; ma = b.Close.rolling(50).mean().values
    for d, _, k, dd, *_ in scan(t, b.Close, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if i + 22 > len(b) or pd.Timestamp(d).year < 1999 or np.isnan(ma[i]): continue
        e = o[i + 1]; m = ma[i]; gap = m / e - 1          # 50d avg distance above entry at signal
        H = h[i + 1:i + 22]; hold = c[i + 21] / e - 1
        tch = np.where(H >= m)[0]                          # first session the high reaches the signal-day 50d avg
        rows.append(dict(t=t, d=d, gap=gap, touched=len(tch) > 0, hold=hold,
                         ma_exit=(m / e - 1) if len(tch) else hold,        # sell at the 50d avg if touched, else day 21
                         after=(c[i + 21] / m - 1) if len(tch) else np.nan, # from 50d-avg touch to day 21
                         p10=(H >= 1.1 * e).any(), p10_ma=((H >= 1.1 * e).any() and abs(gap - .10) < .04),
                         beyond=(H.max() / m - 1) if len(tch) else np.nan))
R = pd.DataFrame(rows); print(f"{len(R)} signals")
for name, s in {'all': R, '50d avg 6-14% above entry (MSFT now ~ +11%)': R[(R.gap > .06) & (R.gap < .14)]}.items():
    T = s[s.touched]
    print(f"\n{name}: n {len(s)}, reach the 50d avg within 21 sessions {s.touched.mean():.0%}")
    print(f"  after touching it: day-21 close vs the 50d-avg price mean {T.after.mean():+.1%}, median {T.after.median():+.1%}, above it {(T.after > 0).mean():.0%}; highest high beyond it median {T.beyond.median():+.1%}")
    print(f"  per trade: hold 21d {s.hold.mean():+.1%} (win {(s.hold > 0).mean():.0%})  vs  sell at 50d avg {s.ma_exit.mean():+.1%} (win {(s.ma_exit > 0).mean():.0%})")
