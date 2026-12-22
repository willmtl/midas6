# D gated on entry liquidity (only open when spreads are tight)

Script: `engine/experiments/dcal_liquid.py` (QQQ, AAPL, TSLA; 0.15-delta weekly double calendar, 2020-03 to 2026-12).
Entry spread = (natural debit - mid debit) / mid debit, open only. Cycles split into quintiles of it; gate = trade only the tightest 20% / 40%.
Fill phi 0 = mid, 0.5 = half way, 1 = natural (bid/ask both ways), fees in. Return on debit per cycle.

## QQQ (n 263, entry spread median 1.3% of debit)
| Fill | All mean / median | Tightest 40% IS | Tightest 40% OOS |
|---|---|---|---|
| mid | +4.6 / +3.3 | +3.2 / +2.0 | +6.6 / +4.1 |
| half | +2.3 / +1.1 | +2.2 / +1.0 | +5.1 / +3.2 (top-5 = 98% of sum) |
| natural | +0.3 / +0.0 | +1.2 / +0.0 | +3.7 / +2.4 (top-5 = 131% of sum) |

Quintiles do not run in order: at natural Q1 +1.7/-0.7, Q2 +3.5/+2.5, Q3 -2.0, Q4 -3.3, Q5 (widest) +1.3/+2.0. At mid the widest quintile is the best (+11.9/+8.8): wide spreads come in high-vol weeks, when the calendar earns the most.
Tight weeks cluster in 2024+ (33 of 53 tightest-20% cycles are OOS), so the gate mostly picks recent years. IS at natural with the gate: median 0.0.

## AAPL / TSLA
Gate makes it worse. AAPL tightest 40% at mid: IS -1.4/-0.5, OOS -1.5/-5.6 (all cycles +4.8/+2.0). TSLA tightest 40% at natural: IS +0.2, OOS -0.2/-1.9.
Tight-spread weeks on single names are calm weeks with thin premium.

## Verdict
Refuted as a gate. Entry liquidity does not pick better cycles; the 40% QQQ OOS gain rests on its top 5 weeks and on the move to tighter spreads in recent years.
What matters is the fill price, not the week: always-on QQQ D is +4.6/+3.3 at mid, +2.3/+1.1 at half, breakeven at natural.
Live rule kept: run D always-on, limit orders at mid with `--reach` steps, no marketable orders.

## Full output
```
entry spread % of debit, quintile edges: 0.6% 1.0% 1.3% 1.6% 2.2% 119.8%
-- phi 0  all: n  263 mean +4.56% med +3.34% win  57% top5/sum   40%
   Q1 spread  0.9%: n   53 mean +3.62% med +0.79% win  53% top5/sum  103%
   Q2 spread  1.1%: n   52 mean +6.67% med +4.55% win  60% top5/sum   90%
   Q3 spread  1.4%: n   53 mean +0.56% med +0.65% win  57% top5/sum  473%
   Q4 spread  1.9%: n   52 mean -0.05% med -1.19% win  46% top5/sum  nan%
   Q5 spread  3.3%: n   53 mean +11.94% med +8.82% win  68% top5/sum   66%
   gate tightest 20%: IS n   20 mean +2.42% med +0.51% win  55% top5/sum  238%
                      OOS n   33 mean +4.35% med +1.57% win  52% top5/sum  125%
   gate tightest 40%: IS n   45 mean +3.16% med +1.96% win  56% top5/sum  144%
                      OOS n   60 mean +6.62% med +4.05% win  57% top5/sum   79%
-- phi 0.5  all: n  263 mean +2.28% med +1.07% win  52% top5/sum   73%
   Q1 spread  0.9%: n   53 mean +2.65% med +0.05% win  51% top5/sum  138%
   Q2 spread  1.1%: n   52 mean +5.08% med +3.53% win  60% top5/sum  113%
   Q3 spread  1.4%: n   53 mean -0.71% med -0.53% win  49% top5/sum  nan%
   Q4 spread  1.9%: n   52 mean -1.67% med -2.59% win  42% top5/sum  nan%
   Q5 spread  3.3%: n   53 mean +6.03% med +5.73% win  60% top5/sum  103%
   gate tightest 20%: IS n   20 mean +1.56% med -0.21% win  50% top5/sum  353%
                      OOS n   33 mean +3.30% med +1.07% win  52% top5/sum  160%
   gate tightest 40%: IS n   45 mean +2.16% med +0.98% win  53% top5/sum  204%
                      OOS n   60 mean +5.13% med +3.21% win  57% top5/sum   98%
-- phi 1  all: n  263 mean +0.26% med +0.01% win  50% top5/sum  587%
   Q1 spread  0.9%: n   53 mean +1.68% med -0.68% win  49% top5/sum  211%
   Q2 spread  1.1%: n   52 mean +3.51% med +2.52% win  58% top5/sum  157%
   Q3 spread  1.4%: n   53 mean -1.95% med -1.50% win  47% top5/sum  nan%
   Q4 spread  1.9%: n   52 mean -3.26% med -3.89% win  42% top5/sum  nan%
   Q5 spread  3.3%: n   53 mean +1.32% med +1.95% win  55% top5/sum  403%
   gate tightest 20%: IS n   20 mean +0.71% med -0.93% win  45% top5/sum  742%
                      OOS n   33 mean +2.26% med +0.57% win  52% top5/sum  227%
   gate tightest 40%: IS n   45 mean +1.16% med +0.01% win  51% top5/sum  365%
                      OOS n   60 mean +3.65% med +2.38% win  55% top5/sum  131%

######## AAPL
entry spread % of debit, quintile edges: 0.6% 2.3% 3.3% 4.9% 7.6% 49.6%
-- phi 0  all: n  178 mean +4.82% med +1.97% win  52% top5/sum   50%
   Q1 spread  1.8%: n   36 mean -2.23% med -0.99% win  44% top5/sum  nan%
   Q2 spread  2.8%: n   35 mean -0.61% med -4.89% win  46% top5/sum  nan%
   Q3 spread  3.8%: n   36 mean +6.11% med +1.62% win  50% top5/sum  118%
   Q4 spread  6.0%: n   35 mean +7.83% med +5.27% win  54% top5/sum   91%
   Q5 spread 12.9%: n   36 mean +12.93% med +9.12% win  64% top5/sum   85%
   gate tightest 20%: IS n   31 mean -1.46% med -0.31% win  48% top5/sum  nan%
                      OOS n    5 mean -7.00% med -7.68% win  20% top5/sum  nan%
   gate tightest 40%: IS n   58 mean -1.41% med -0.45% win  48% top5/sum  nan%
                      OOS n   13 mean -1.51% med -5.60% win  31% top5/sum  nan%
-- phi 0.5  all: n  178 mean -0.87% med -3.41% win  44% top5/sum  nan%
   Q1 spread  1.8%: n   36 mean -4.59% med -3.22% win  42% top5/sum  nan%
   Q2 spread  2.8%: n   35 mean -4.21% med -8.03% win  40% top5/sum  nan%
   Q3 spread  3.8%: n   36 mean +1.74% med -2.18% win  47% top5/sum  369%
   Q4 spread  6.0%: n   35 mean +2.39% med -3.63% win  46% top5/sum  259%
   Q5 spread 12.9%: n   36 mean +0.31% med -2.26% win  47% top5/sum 2660%
   gate tightest 20%: IS n   31 mean -3.64% med -1.80% win  45% top5/sum  nan%
                      OOS n    5 mean -10.43% med -11.29% win  20% top5/sum  nan%
   gate tightest 40%: IS n   58 mean -4.44% med -3.22% win  43% top5/sum  nan%
                      OOS n   13 mean -4.22% med -8.03% win  31% top5/sum  nan%
-- phi 1  all: n  178 mean -5.96% med -7.56% win  38% top5/sum  nan%
   Q1 spread  1.8%: n   36 mean -6.90% med -4.25% win  39% top5/sum  nan%
   Q2 spread  2.8%: n   35 mean -7.71% med -10.06% win  40% top5/sum  nan%
   Q3 spread  3.8%: n   36 mean -2.47% med -6.59% win  39% top5/sum  nan%
   Q4 spread  6.0%: n   35 mean -2.75% med -7.67% win  40% top5/sum  nan%
   Q5 spread 12.9%: n   36 mean -9.94% med -11.74% win  31% top5/sum  nan%
   gate tightest 20%: IS n   31 mean -5.79% med -3.26% win  42% top5/sum  nan%
                      OOS n    5 mean -13.78% med -14.82% win  20% top5/sum  nan%
   gate tightest 40%: IS n   58 mean -7.40% med -4.25% win  41% top5/sum  nan%
                      OOS n   13 mean -6.87% med -10.06% win  31% top5/sum  nan%

######## TSLA
entry spread % of debit, quintile edges: 0.7% 1.8% 2.6% 3.6% 5.6% 24.1%
-- phi 0  all: n  157 mean +4.21% med +2.19% win  55% top5/sum   62%
   Q1 spread  1.3%: n   32 mean -1.41% med +0.19% win  50% top5/sum  nan%
   Q2 spread  2.2%: n   31 mean +8.69% med +13.61% win  61% top5/sum   80%
   Q3 spread  3.1%: n   31 mean -0.57% med +0.11% win  52% top5/sum  nan%
   Q4 spread  4.3%: n   31 mean +6.60% med +1.71% win  52% top5/sum  158%
   Q5 spread  7.5%: n   32 mean +7.81% med +6.22% win  59% top5/sum  103%
   gate tightest 20%: IS n    8 mean +5.04% med +3.72% win  50% top5/sum  163%
                      OOS n   24 mean -3.56% med -0.30% win  50% top5/sum  nan%
   gate tightest 40%: IS n   33 mean +4.74% med +8.12% win  55% top5/sum  106%
                      OOS n   30 mean +2.26% med +1.37% win  57% top5/sum  298%
-- phi 0.5  all: n  157 mean +0.77% med -0.43% win  49% top5/sum  318%
   Q1 spread  1.3%: n   32 mean -2.62% med -1.51% win  41% top5/sum  nan%
   Q2 spread  2.2%: n   31 mean +6.30% med +11.84% win  61% top5/sum  103%
   Q3 spread  3.1%: n   31 mean -3.17% med -2.59% win  45% top5/sum  nan%
   Q4 spread  4.3%: n   31 mean +2.91% med -2.91% win  48% top5/sum  330%
   Q5 spread  7.5%: n   32 mean +0.53% med -0.78% win  50% top5/sum 1171%
   gate tightest 20%: IS n    8 mean +3.43% med +1.62% win  50% top5/sum  207%
                      OOS n   24 mean -4.64% med -1.51% win  38% top5/sum  nan%
   gate tightest 40%: IS n   33 mean +2.46% med +6.61% win  55% top5/sum  188%
                      OOS n   30 mean +1.00% med -0.28% win  47% top5/sum  642%
-- phi 1  all: n  157 mean -2.47% med -3.01% win  45% top5/sum  nan%
   Q1 spread  1.3%: n   32 mean -3.82% med -2.75% win  41% top5/sum  nan%
   Q2 spread  2.2%: n   31 mean +3.95% med +8.26% win  61% top5/sum  153%
   Q3 spread  3.1%: n   31 mean -5.69% med -5.25% win  42% top5/sum  nan%
   Q4 spread  4.3%: n   31 mean -0.62% med -7.29% win  39% top5/sum  nan%
   Q5 spread  7.5%: n   32 mean -6.02% med -7.04% win  41% top5/sum  nan%
   gate tightest 20%: IS n    8 mean +1.85% med -0.45% win  50% top5/sum  323%
                      OOS n   24 mean -5.71% med -2.75% win  38% top5/sum  nan%
   gate tightest 40%: IS n   33 mean +0.22% med +5.23% win  55% top5/sum 1937%
                      OOS n   30 mean -0.24% med -1.86% win  47% top5/sum  nan%
```

## Entry vs exit cost (2026-12-22, follow-up)
Cost of natural vs mid, % of mid debit, per cycle:
| | Entry mean / median | Exit mean / median |
|---|---|---|
| QQQ | 2.9% / 1.4% | 1.6% / 0.9% |
| AAPL | 6.7% / 3.8% | 4.9% / 2.9% |
TSLA not run (ThetaData session taken by another job). Exit is cheaper than entry: the 7d shorts settle at intrinsic (no spread), only the two ~23d longs are sold. Entry pays all four legs; its mean sits above the median because of a few wide high-vol weeks.

## Rerun at 15:50 quotes (QUOTE=15:50, 2026-12-22): the runs above priced at the 16:15 close
```

######## QQQ
cost of natural vs mid, % of mid debit: entry mean 4.9% med 2.7% | exit mean 3.4% med 1.7%
entry spread % of debit, quintile edges: 0.7% 1.5% 2.2% 3.4% 7.3% 45.7%
-- phi 0  all: n  263 mean +3.98% med +2.76% win  57% top5/sum   45%
   Q1 spread  1.1%: n   53 mean -2.64% med -0.57% win  49% top5/sum  nan%
   Q2 spread  1.8%: n   52 mean +7.20% med +5.66% win  60% top5/sum   66%
   Q3 spread  2.7%: n   53 mean +5.63% med +2.96% win  64% top5/sum   61%
   Q4 spread  4.8%: n   52 mean +1.70% med +4.85% win  54% top5/sum  244%
   Q5 spread 10.9%: n   53 mean +8.03% med +3.52% win  58% top5/sum   95%
   gate tightest 20%: IS n   30 mean +0.19% med +1.43% win  57% top5/sum 2706%
                      OOS n   91 mean +4.18% med +2.29% win  59% top5/sum   73%
   gate tightest 40%: IS n   59 mean +3.53% med +1.47% win  56% top5/sum   96%
                      OOS n  110 mean +4.07% med +2.58% win  59% top5/sum   64%
-- phi 0.5  all: n  263 mean -0.05% med -0.90% win  47% top5/sum  nan%
   Q1 spread  1.1%: n   53 mean -3.96% med -1.49% win  47% top5/sum  nan%
   Q2 spread  1.8%: n   52 mean +4.76% med +3.34% win  54% top5/sum   89%
   Q3 spread  2.7%: n   53 mean +2.91% med +1.19% win  51% top5/sum  111%
   Q4 spread  4.8%: n   52 mean -2.83% med -0.97% win  48% top5/sum  nan%
   Q5 spread 10.9%: n   53 mean -1.10% med -4.97% win  36% top5/sum  nan%
   gate tightest 20%: IS n   30 mean -2.01% med -0.40% win  50% top5/sum  nan%
                      OOS n   91 mean +2.38% med +0.69% win  52% top5/sum  121%
   gate tightest 40%: IS n   59 mean +0.84% med -1.03% win  49% top5/sum  354%
                      OOS n  110 mean +2.10% med +1.24% win  53% top5/sum  117%
-- phi 1  all: n  263 mean -3.78% med -3.96% win  40% top5/sum  nan%
   Q1 spread  1.1%: n   53 mean -5.27% med -3.32% win  42% top5/sum  nan%
   Q2 spread  1.8%: n   52 mean +2.38% med +0.76% win  52% top5/sum  160%
   Q3 spread  2.7%: n   53 mean +0.26% med -0.53% win  47% top5/sum 1139%
   Q4 spread  4.8%: n   52 mean -7.15% med -5.76% win  37% top5/sum  nan%
   Q5 spread 10.9%: n   53 mean -9.05% med -12.42% win  25% top5/sum  nan%
   gate tightest 20%: IS n   30 mean -4.18% med -2.00% win  43% top5/sum  nan%
                      OOS n   91 mean +0.60% med -1.04% win  49% top5/sum  447%
   gate tightest 40%: IS n   59 mean -1.79% med -3.41% win  44% top5/sum  nan%
                      OOS n  110 mean +0.17% med -0.21% win  50% top5/sum 1366%
```
QQQ D at 15:50, per cycle mean / median: mid +3.98 / +2.76, half -0.05 / -0.90, natural -3.78 / -3.96.
15:50 entry cost median 2.7% (16:15 close: 1.4%), exit 1.7% (0.9%). Gate verdict unchanged (OOS gains rest on top-5 weeks).
At 15:30 the measured entry cost is ~0.8% median (`dcal_tod.md`); a 15:30 backtest is still to run.
