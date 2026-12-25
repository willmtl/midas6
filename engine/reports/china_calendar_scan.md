# Other yearly moments in Chinese stocks, besides Lunar New Year (2026-12-25)

Script: `experiments/china_calendar_scan.py`. CSI 500 / 1000 / 300 (Eastmoney, 2005+, price only); ASHS / ASHR 2015+ net of 10 bp.
8 holidays or meetings and 12 month-ends x 3 windows = 60 tests, plus calendar months and a blind 8-session scan.

- **Lunar New Year is the only event good in both halves** (p < 0.10 each, all 3 windows). February is the same effect: CSI 500 +8.0% 10/10
  (2005-14), +4.6% 10/12 (2015+).
- **Runner-up, first 5 sessions of November:** CSI 300 2015+ +2.89%, 11/12, t 3.5; best-of-12-month-ends p 0.028. But 2005-14 only +1.02%, 7/10, t 1.0.
  ASHR +3.56%, 11/12, less best 2 +2.58%; minus SPY +2.00%, 8/12, t 1.7. Watch list, not confirmed.
- National Day, Labour Day, Qingming, New Year, Mid-Autumn, Two Sessions: no edge in both halves. New Year was +4.9% 8/9 to 2014, +0.2% since.
- Dragon Boat (June) is the only event weak in both halves: CSI 500 -4.0% 2/7, -1.8% 6/12. n small, t -1.3 / -0.8: not a short.
- Blind scan: window quality in 2005-14 has rank correlation +0.01 with 2015+ (CSI 500). Only the ~Feb 8 window (Lunar New Year) carried over well.
- ASHR turn-of-month rule (log 227): without the October month-end +0.60% a trade, t 2.0 (all +0.70%, t 2.5), so it does not rest on November alone.
