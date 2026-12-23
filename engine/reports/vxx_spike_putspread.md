# VXX put spread after a VIX spike (video 1uiPBgKS2ZY)

Video claim (QuantConnect, 2019-02..2026-11): 14 trades, 12 winners, +27.9% total, max DD 7.2%, avg trade +43%; outright put similar.

Rules: VIX close > 26 (skip if VIX/VIX3M > 1.15), buy ~6-month ATM VXX put, sell put at half spot, same expiry;
one add-on spread if VIX reaches 1.2x entry VIX; 5% of account per spread; exit at +100% (weekly marks) or 21 days
before expiry. ThetaData 15:50 quotes, fills halfway mid-to-far side. Script `engine/experiments/vxx_spike_putspread.py`,
table in `vxx_spike_putspread.txt`.

## Result: replicates

| | n | win | mean | median | worst | account (5% each) | without best trade |
|---|---|---|---|---|---|---|---|
| spread | 15 | 87% | +38% | +41% | -59% | +28.1% | +23.3% |
| put | 15 | 80% | +38% | +37% | -61% | +28.8% | +23.5% |

Tails/eras (spread, per trade):
- 2020-21 (4 trades): +82, +41, +47, +80.
- 2022-23 (5): -59 (Nov-21 entry, 2022 grind higher), +6, +25, +63, +96.
- 2024-26 (6): +48, +31, +84, +28, then 2 still open marked 2026-12-22 at -17 and +9.
- No single trade carries it: without the best, +23%. Positive in each era.

## Verdict

Real but small. VXX contango decay after spikes works as the video says (our 15 trades ~ their 14). Account effect:
~+28% simple over 7.8 years = ~3.6%/yr, capital idle most of the time. Short put leg adds nothing vs the outright put.
Not adopted as a standalone; a possible small sleeve on top of the stack if VIX > 26 regimes recur. Overlaps
the vol-short exposure the stack already carries in spikes (check correlation before adding).

Shortcuts: exits checked on weekly marks only (TP could fire a few days earlier); reverse splits handled by trying
roots VXX1/VXX2 around 2021-04-23, 2023-03-07, 2024-07-24.
