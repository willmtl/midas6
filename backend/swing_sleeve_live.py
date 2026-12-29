"""Live signals of the 4% pullback swing sleeve (engine/reports/swing_wheel_mix.md best mix: sleeve weight 30%, 5 slots of 6%
of equity, funded from the stack). Same rule as swing_dump.py's 'pullback10': swing_scanner BUY rule on this year's
point-in-time top 100, 4%-day signals only on volume >= 1.3x the prior 50-day average (since 2026-12-29), then the first close within 10 sessions <= 97% of the signal close; buy the next open; exit at +20%
(limit) or after 21 sessions at the close, no stop. Prints only, places nothing: today's buys, signals still waiting for
their pullback, and the entries the rule would hold now (with exit price and date).
  deck-stack exec backend -- sh -c "python swing_sleeve_live.py [equity]"
shortcut: yfinance adjusted daily bars (the backtest used DB candles); positions are the rule's, not IBKR's: check them by hand."""
import sys
import numpy as np, pandas as pd, yfinance as yf
from swing_scanner import scan, pit_top, skip_low_vol

EQ = float(sys.argv[1]) if len(sys.argv) > 1 else None
U = sorted(t.replace(".", "-") for t in pit_top()[pd.Timestamp.today().year])
px = yf.download(U, period="3y", auto_adjust=True, progress=False, group_by="ticker")
buy, wait, hold = [], [], []
for t in U:
    b = px[t].dropna()
    if len(b) < 300:
        continue
    o, h, c = b.Open.values, b.High.values, b.Close.values
    n = len(c) - 1
    for d, _, k, *_ in scan(t, b.Close, 45):   # 45 sessions back: signal + 10 to the pullback + 1 + 21 held
        s = b.index.get_loc(pd.Timestamp(d))
        j = next((j for j in range(s + 1, min(s + 11, n + 1)) if c[j] <= .97 * c[s]), None)
        if skip_low_vol(k, b.Volume, d, None if j is None else b.index[j]):
            continue
        if j is None:
            if s + 10 > n:
                wait.append((t, d, .97 * c[s], f"{s + 10 - n} sessions"))
        elif j == n:
            buy.append((t, d, c[n]))
        else:
            e, x = o[j + 1], np.flatnonzero(h[j + 1:n + 1] >= o[j + 1] * 1.2)
            if not x.size and n - j < 21:   # still held: no +20% touch, under 21 sessions
                hold.append((t, b.index[j + 1].date(), e, e * 1.2, 21 - (n - j), c[n] / e - 1))
size = f"${EQ * .06:,.0f} each" if EQ else "6% of equity each"
print(f"bars to {px.index[-1].date()}; slots: 5, {size}; held by the rule now: {len(hold)}")
for t, d, x in buy:
    print(f"BUY next open  {t:<6} signal {d}  close {x:.2f}  then sell limit +20% of the fill, or at the close in 21 sessions")
for t, d, x, until in wait:
    print(f"wait           {t:<6} signal {d}  buy if a close <= {x:.2f} within {until}")
for t, d, e, tp, left, r in hold:
    print(f"held           {t:<6} in {d} at {e:.2f}  limit {tp:.2f}  {left} sessions left  now {r:+.1%}")
if not (buy or wait or hold):
    print("nothing")
