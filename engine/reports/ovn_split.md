# ovn_split: overnight returns by night type (video obY8l6-sTnY)

Video claim (S&P 500, 2014 - 2026-09, no costs): weekday nights +0.036% (PF 1.30), weekends +0.011% (PF 1.07),
holiday nights -0.042% (PF 0.77, n 121); suggests trading weekday nights only and dropping holidays.

Test: close -> next open on SPY/QQQ/IWM adjusted bars, split into weekday nights, weekends (Fri -> Mon) and holiday nights
(a closed weekday in between), per era (93-13, 14-19, 20-23, 24+). Books pay 1 bp a round trip.

Results (`ovn_split.txt`):
- Weekday nights: positive in every era and ticker (SPY 2.7-4.3 bp, QQQ 5.1-6.2 bp, IWM 2.8-8.0 bp; t 1.3-3.2).
- Weekends: positive except 2020-23 (SPY -8.5 bp, QQQ -11 bp, IWM -0.2 bp); the largest mean in 24+ (12-17 bp).
- Holidays: about 0 and noise everywhere (n 30-184, |t| <= 0.62); the sign flips by era and ticker (IWM 20-23 +11.6 bp).
- Book Sharpe, all nights vs weekday only vs no holidays:
  - SPY 0.61/0.47/0.65, 0.51/0.50/0.60, 0.16/0.54/0.16, 1.11/0.79/1.16
  - QQQ 0.71/0.60/0.75, 0.88/1.00/0.94, 0.26/0.73/0.30, 1.16/0.78/1.15
  - IWM 0.72/0.58/0.75, 0.60/0.49/0.66, 0.78/0.92/0.74, 0.93/0.56/1.00
  - Weekday only wins only in 2020-23 (when weekends lost); it loses in 24+ in all three.

Verdict: refuted as a new edge. The holiday loss is a small-sample artifact (no era or ticker is significant). Dropping holidays nudges
Sharpe by noise (+0.0-0.09). Weekday-only is a 2020-23 fit. The overnight drift itself is already known (RESEARCH_LOG: overnight
section; wheel_overnight refuted), so nothing to add to the stack.
