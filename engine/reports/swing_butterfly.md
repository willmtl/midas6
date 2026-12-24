# Call butterfly centred at the +20% swing target: refuted (2026-12-24)

Script: `engine/experiments/swing_wheel/swing_options_l12.py 17`. Output: `swing_options_l12.txt`.
List 12 idea 17.

## Setup
- Trades: the 102 pullback10 4% day swings.
- Structure: call butterfly at 1.10 / 1.20 / 1.30 × entry open (long 1, short 2, long 1), first expiry 25-45 days out.
- Each leg is filled at its own ask or bid at entry and at exit (EOD), unwound at the swing exit.

## Results (per $ of debit)
| | mean | median | worst | best |
|---|---|---|---|---|
| butterfly IS | -17.33 | -94.57 | -305 | 915 |
| butterfly OOS | 70.65 | 90.41 | -209 | 280 |
| ATM/+20% call spread IS / OOS | 34.16 / 93.94 | 21.95 / 129.04 | -101 / -100 | |

- Overshoot: 0% of trades closed above +30% (the butterfly's dead zone), 62% (IS) / 72% (OOS) closed inside +10..30%, and the target was hit 44% of the time.

## Verdict
Refuted. The stock almost never overshoots, but that does not help: a butterfly only pays near expiry, the swing exits weeks before, and unwinding 4 legs at bid/ask can cost more than the debit (worst -305% of debit). The IS median is -95%. The vertical dominates in both halves.

## Caveats
- EOD quotes. A 15:50 or mid fill would narrow the loss, but not the timing problem.
