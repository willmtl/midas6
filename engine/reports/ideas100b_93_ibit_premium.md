# Idea 93: IBIT opening premium / discount to bitcoin

## Verdict: REFUTED

IBIT opening premium vs bitcoin: premium at 09:35 = IBIT 09:30-bar close / (BTC-USD 09:30-bar close x prior-day 15:55 IBIT/BTC ratio) - 1.
Buy IBIT at 09:40 (the bar after the signal) when the discount is larger than 10 / 20 / 30 bp, exit 10:00 / 11:00 / close, 2 bp cost.
Data: EODHD 5m IBIT (2024-01-11 on) and BTC-USD.CC (2020 on), 645 usable days (2024: 164, 2025+: 478).

- The discount does not close. Convergence (IBIT minus BTC from 09:40) after a discount larger than 10 bp: to 10:00, 2024 median
  +5.8 bp vs +4.7 bp on all days; 2025+ -0.8 vs -0.1. To the close: 2024 -4.9 vs -2.9; 2025+ -0.7 vs +0.9. The premium deciles show
  no slope in 2025+: the bottom decile (-26 bp) converges +1.4 bp to 10:00, and the top decile (+33 bp) -1.1 bp.
- The opening "premium" (p10 -18 bp, p90 +24 bp) is mostly timing and print noise between the two 5m feeds, not a tradable mispricing.
- Trade, discount larger than 10 bp, to 10:00: 2024 median +17.7 bp (hit 60%, n 52) vs 2025+ -14.0 bp (hit 37%, n 83). The sign flips.
  To the close the trade is just bitcoin beta (p10 -215 bp / p90 +227 bp); the 2025+ median is +0.4 and the ex-top-10-days mean is -14.7.
- At 30 bp (n 9 / 12) the 2024 close +136 bp median is bitcoin direction; convergence over the same window is -19 bp.
- Variants: 3 thresholds x 3 exits, plus deciles. None converges in both halves.
- Caveat: the NAV proxy is the 16:00 IBIT/BTC ratio, not the official NAV (the CF Benchmarks reference rate), and the 5m bar closes are not
  synchronised quotes. A sharper test would need the IBIT NBBO with 1-second BTC spot, but the null convergence makes it unlikely to pay.

## Output

```
IBIT 2024-01-11 10:25:00-05:00 .. 2026-12-24 13:00:00-05:00; BTC 2019-12-31 19:00:00-05:00 .. 2026-12-24 22:30:00-05:00
days 645; premium bp: median -0.6 p10 -18.0 p90 +23.5

=== discount > 10 bp at 09:35 (buy IBIT 09:40; bp, net of 2 bp for the trade, convergence gross)
  2024 -> 10:00  trade n   52 med  +17.7 p10  -60.8 p90  +80.8 hit 60% mean   +7.0 | ex-top10 mean   +8.1
  2024 -> 10:00  conv  n   52 med   +5.8 p10  -23.5 p90  +26.1 hit 54% mean   +2.1 | ex-top10 mean   +0.7   | all days conv n  164 med   +4.7 p10  -22.1 p90  +23.9 hit 59% mean   +2.3 | ex-top10 mean   +3.0
  2024 -> 11:00  trade n   52 med   +2.1 p10 -150.4 p90 +124.8 hit 50% mean   -4.7 | ex-top10 mean   +4.3
  2024 -> 11:00  conv  n   52 med   +2.5 p10  -25.7 p90  +17.9 hit 56% mean   -1.0 | ex-top10 mean   +2.6   | all days conv n  164 med   +2.3 p10  -24.2 p90  +22.1 hit 55% mean   +0.3 | ex-top10 mean   +1.0
  2024 -> close  trade n   51 med   -4.8 p10 -215.7 p90 +227.3 hit 49% mean   +4.7 | ex-top10 mean   -3.3
  2024 -> close  conv  n   51 med   -4.9 p10  -30.8 p90  +23.6 hit 39% mean   -4.0 | ex-top10 mean   -4.9   | all days conv n  161 med   -2.9 p10  -33.5 p90  +27.7 hit 42% mean   -3.1 | ex-top10 mean   -2.0
  2025+ -> 10:00  trade n   83 med  -14.0 p10  -74.0 p90  +54.0 hit 37% mean  -12.1 | ex-top10 mean   -8.0
  2025+ -> 10:00  conv  n   81 med   -0.8 p10  -23.9 p90  +15.7 hit 46% mean   -2.7 | ex-top10 mean   -2.2   | all days conv n  478 med   -0.1 p10  -18.0 p90  +15.9 hit 49% mean   -0.3 | ex-top10 mean   -0.1
  2025+ -> 11:00  trade n   83 med   -0.6 p10 -136.3 p90 +107.6 hit 48% mean   -8.5 | ex-top10 mean   -5.0
  2025+ -> 11:00  conv  n   81 med   +0.4 p10  -25.3 p90  +21.1 hit 53% mean   -1.4 | ex-top10 mean   -0.0   | all days conv n  478 med   +0.5 p10  -15.5 p90  +16.2 hit 53% mean   +0.5 | ex-top10 mean   +1.0
  2025+ -> close  trade n   83 med   +0.4 p10 -215.3 p90 +201.3 hit 51% mean  -15.0 | ex-top10 mean  -14.7
  2025+ -> close  conv  n   82 med   -0.7 p10  -20.9 p90  +13.0 hit 46% mean   -3.1 | ex-top10 mean   -0.8   | all days conv n  473 med   +0.9 p10  -18.4 p90  +14.5 hit 55% mean   -0.7 | ex-top10 mean   -0.5

=== discount > 20 bp at 09:35 (buy IBIT 09:40; bp, net of 2 bp for the trade, convergence gross)
  2024 -> 10:00  trade n   26 med  +16.1 p10  -91.9 p90  +77.9 hit 58% mean   -0.1 | ex-top10 mean   -0.1
  2024 -> 10:00  conv  n   26 med   -3.6 p10  -32.7 p90  +28.8 hit 46% mean   +0.1 | ex-top10 mean   +0.1   | all days conv n  164 med   +4.7 p10  -22.1 p90  +23.9 hit 59% mean   +2.3 | ex-top10 mean   +3.0
  2024 -> 11:00  trade n   26 med  -25.4 p10 -164.3 p90 +111.6 hit 42% mean  -33.7 | ex-top10 mean  -33.7
  2024 -> 11:00  conv  n   26 med   +3.1 p10  -32.0 p90  +16.9 hit 54% mean   -2.3 | ex-top10 mean   -2.3   | all days conv n  164 med   +2.3 p10  -24.2 p90  +22.1 hit 55% mean   +0.3 | ex-top10 mean   +1.0
  2024 -> close  trade n   25 med  +62.4 p10 -251.0 p90 +268.4 hit 56% mean  +38.3 | ex-top10 mean  +38.3
  2024 -> close  conv  n   25 med   -4.9 p10  -34.4 p90  +28.7 hit 40% mean   -2.7 | ex-top10 mean   -2.7   | all days conv n  161 med   -2.9 p10  -33.5 p90  +27.7 hit 42% mean   -3.1 | ex-top10 mean   -2.0
  2025+ -> 10:00  trade n   31 med   -9.4 p10  -71.5 p90  +67.5 hit 32% mean   -4.5 | ex-top10 mean   -4.5
  2025+ -> 10:00  conv  n   31 med   +0.7 p10  -19.3 p90  +15.9 hit 55% mean   -0.9 | ex-top10 mean   -0.9   | all days conv n  478 med   -0.1 p10  -18.0 p90  +15.9 hit 49% mean   -0.3 | ex-top10 mean   -0.1
  2025+ -> 11:00  trade n   31 med  +12.5 p10 -122.2 p90 +103.4 hit 52% mean   -1.2 | ex-top10 mean   -1.2
  2025+ -> 11:00  conv  n   31 med   +2.9 p10  -19.5 p90  +20.0 hit 65% mean   +1.3 | ex-top10 mean   +1.3   | all days conv n  478 med   +0.5 p10  -15.5 p90  +16.2 hit 53% mean   +0.5 | ex-top10 mean   +1.0
  2025+ -> close  trade n   31 med  -12.3 p10 -216.4 p90 +236.4 hit 42% mean  -11.5 | ex-top10 mean  -11.5
  2025+ -> close  conv  n   31 med   +2.5 p10  -23.3 p90  +12.7 hit 55% mean   -1.0 | ex-top10 mean   -1.0   | all days conv n  473 med   +0.9 p10  -18.4 p90  +14.5 hit 55% mean   -0.7 | ex-top10 mean   -0.5

=== discount > 30 bp at 09:35 (buy IBIT 09:40; bp, net of 2 bp for the trade, convergence gross)
  2024 -> 10:00  trade n    9 med  +55.0 p10  -80.3 p90 +102.5 hit 56% mean  +22.2 | ex-top10 mean  +22.2
  2024 -> 10:00  conv  n    9 med   +1.5 p10  -32.9 p90  +40.9 hit 56% mean   +3.7 | ex-top10 mean   +3.7   | all days conv n  164 med   +4.7 p10  -22.1 p90  +23.9 hit 59% mean   +2.3 | ex-top10 mean   +3.0
  2024 -> 11:00  trade n    9 med  +29.2 p10 -116.4 p90 +154.1 hit 56% mean   +8.0 | ex-top10 mean   +8.0
  2024 -> 11:00  conv  n    9 med   +4.4 p10  -40.2 p90  +23.9 hit 56% mean   -2.2 | ex-top10 mean   -2.2   | all days conv n  164 med   +2.3 p10  -24.2 p90  +22.1 hit 55% mean   +0.3 | ex-top10 mean   +1.0
  2024 -> close  trade n    9 med +135.7 p10 -193.5 p90 +424.7 hit 78% mean +138.8 | ex-top10 mean +138.8
  2024 -> close  conv  n    9 med  -19.2 p10  -29.6 p90  +29.7 hit 44% mean   -3.6 | ex-top10 mean   -3.6   | all days conv n  161 med   -2.9 p10  -33.5 p90  +27.7 hit 42% mean   -3.1 | ex-top10 mean   -2.0
  2025+ -> 10:00  trade n   12 med   -3.4 p10  -58.6 p90  +49.8 hit 50% mean   +2.9 | ex-top10 mean   +2.9
  2025+ -> 10:00  conv  n   12 med   +2.1 p10  -19.0 p90  +27.4 hit 58% mean   +3.6 | ex-top10 mean   +3.6   | all days conv n  478 med   -0.1 p10  -18.0 p90  +15.9 hit 49% mean   -0.3 | ex-top10 mean   -0.1
  2025+ -> 11:00  trade n   12 med   -3.7 p10 -116.2 p90 +209.7 hit 50% mean  +12.7 | ex-top10 mean  +12.7
  2025+ -> 11:00  conv  n   12 med   +4.7 p10  -19.5 p90  +20.7 hit 75% mean   +2.2 | ex-top10 mean   +2.2   | all days conv n  478 med   +0.5 p10  -15.5 p90  +16.2 hit 53% mean   +0.5 | ex-top10 mean   +1.0
  2025+ -> close  trade n   12 med  +16.5 p10 -210.4 p90 +375.0 hit 50% mean  +32.2 | ex-top10 mean  +32.2
  2025+ -> close  conv  n   12 med   +6.2 p10  -22.9 p90  +15.4 hit 58% mean   +2.0 | ex-top10 mean   +2.0   | all days conv n  473 med   +0.9 p10  -18.4 p90  +14.5 hit 55% mean   -0.7 | ex-top10 mean   -0.5

premium deciles (all days), convergence to 10:00 / close, median bp, by half:
2024
     prem   c10  ccl   n
dec                     
0   -26.2  -2.3 -4.9  30
1   -13.7   9.7 -4.5  21
2    -7.7  11.2 -1.8  10
3    -5.0  -4.0  4.0   3
4    -1.7   2.1  5.1  10
5     0.8   0.5 -4.4   7
6     4.1   4.0 -8.9   8
7     8.3   6.9 -7.7  16
8    18.0  -3.0 -1.9  28
9    36.6  11.2 -5.9  31
2025+
     prem  c10  ccl   n
dec                    
0   -25.7  1.4  2.3  35
1   -13.4 -1.6 -2.1  43
2    -7.6  0.2  1.6  55
3    -4.1  1.2  1.6  61
4    -1.6  0.3  2.5  55
5     0.6 -0.4 -1.1  57
6     3.9 -0.8  1.9  56
7     9.6  0.1  0.6  49
8    18.1 -0.3 -1.7  36
9    33.4 -1.1 -5.7  34
```
