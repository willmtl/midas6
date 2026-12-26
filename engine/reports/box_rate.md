# Box-spread borrowing rate, XSP (2026-12-26)

Script `engine/experiments/box_rate.py`, output `box_rate.txt`. Cached XSP EOD chain, last day 2026-12-11, expiries 20-56 days
(cache holds <= 60 DTE only). Every short box with K1 < 0.9 spot and K2 > 1.1 spot.

- At mid: implied rate 4.3-4.5% (median per expiry, 49-56 days: 4.50%, 4.29%).
- At the touch (all 4 legs crossing the spread): 28-36% at best. On a 1-2 month box, the four half-spreads are a big fraction of
  the interest, so short boxes only pay with a patient combo limit order near mid.
- The spread cost is paid once per box: cost per year ~ (legs' spread paid) / width / years. A 1-year box with wide strikes
  turns the same spread into ~0.1-0.3%/yr.

Not measured: long-dated boxes (no >60 DTE XSP/SPX quotes cached); real combo fill rates. Not used: leverage is off by user choice.
