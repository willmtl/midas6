# Weekly double calendar D on the Mag 7 (2026-12-21, `experiments/mag7_dcal.py`)

Stack's D rules on single names: 0.15-delta ~7d short put + call, same strikes ~30d long, all four closed at the short expiry,
weekly. ThetaData EOD chains 2020-03 to 2026-12-21, $0.65/leg, weekly booking. Fill: mid, or half way to the far side.
Sleeve = 3% of equity debit per week, as the whole account (rest idle) or next to buy-and-hold of the same stock.
IS < 2024, OOS 2024+. Rates: 3m T-bill from ThetaData 2024+, annual averages before (FRED blocked here, free tier).
Reference QQQ (dcal_keep.py): +3.41%/week on debit at mid, +1.70% at 25% to the far side.

## Summary (per cycle return on debit; CAGR / Sharpe / DD)

| Name | fill | mean / median / win per cycle | IS mean | OOS mean | sum w/o top 5 | D alone 3%/wk | stock | stock + D |
|---|---|---|---|---|---|---|---|---|
| MSFT | mid | -5.0% / -2.2% / 46% | -9.1% | +5.1% | -11.57 | -3.92% / -0.33 | 15.23% / 0.62 / -37.56% | 13.94% / 0.55 / -43.98% |
| MSFT | half | -7.6% / -9.6% / 32% | -9.6% | -2.6% | -16.63 | -6.30% / -1.22 | 15.23% / 0.62 / -37.56% | 10.88% / 0.47 / -46.30% |
| AAPL | mid | +4.8% / +2.0% / 52% | +2.9% | +10.1% | +4.29 | 3.43% / 0.89 | 24.90% / 0.88 / -33.43% | 27.38% / 0.98 / -28.90% |
| AAPL | half | -0.9% / -3.4% / 44% | -2.9% | +4.7% | -5.06 | -0.70% / -0.14 | 24.90% / 0.88 / -33.43% | 24.97% / 0.85 / -34.73% |
| NVDA | mid | -1.7% / -2.7% / 45% | -1.7% | -1.6% | -6.83 | -1.48% / -0.36 | 55.99% / 1.09 / -66.36% | 54.69% / 1.06 / -68.33% |
| NVDA | half | -6.5% / -7.1% / 39% | -7.8% | -4.6% | -15.42 | -6.59% / -1.37 | 55.99% / 1.09 / -66.36% | 52.42% / 1.00 / -72.96% |
| AMZN | mid | +2.3% / +0.7% / 51% | +0.7% | +7.0% | +0.49 | 1.88% / 0.51 | 15.80% / 0.59 / -56.15% | 17.52% / 0.64 / -54.48% |
| AMZN | half | -2.5% / -3.8% / 43% | -4.4% | +3.1% | -8.47 | -2.37% / -0.54 | 15.80% / 0.59 / -56.15% | 14.67% / 0.54 / -66.00% |
| META | mid | +3.4% / +2.6% / 57% | +5.8% | -0.8% | +1.38 | 2.51% / 0.69 | 20.91% / 0.65 / -76.74% | 22.05% / 0.71 / -69.16% |
| META | half | -2.4% / -1.7% / 45% | -1.3% | -4.3% | -8.42 | -2.01% / -0.46 | 20.91% / 0.65 / -76.74% | 19.61% / 0.62 / -79.57% |
| GOOGL | mid | +1.8% / +0.1% / 50% | +0.2% | +7.0% | -0.60 | 1.64% / 0.38 | 23.00% / 0.79 / -44.32% | 24.37% / 0.84 / -41.43% |
| GOOGL | half | -8.9% / -9.1% / 35% | -11.3% | -1.4% | -22.49 | -11.67% / -1.51 | 23.00% / 0.79 / -44.32% | 18.27% / 0.60 / -58.68% |
| TSLA | mid | +4.2% / +2.2% / 55% | +4.0% | +4.7% | +2.53 | 2.70% / 0.77 | 35.69% / 0.80 / -73.63% | 38.37% / 0.85 / -64.37% |
| TSLA | half | +0.8% / -0.4% / 49% | +0.1% | +3.1% | -2.62 | 0.52% / 0.16 | 35.69% / 0.80 / -73.63% | 36.71% / 0.82 / -69.51% |

## Verdict
Refuted. At mid 5 of 7 names have a positive mean (AAPL +4.8, TSLA +4.2, META +3.4, AMZN +2.3, GOOGL +1.8) but medians are
0 to +2.6% and MSFT/NVDA lose. Half way to the far side (realistic for single-name spreads) every name but TSLA loses on
mean and median; TSLA +0.8% mean / -0.4% median. MSFT is worst-but-one: -5.0% mean / -2.2% median at mid, -7.6% / -9.6% at
half; MSFT + D 13.94 / 0.55 / -43.98 vs MSFT alone 15.23 / 0.62 / -37.56. QQQ's D edge does not carry to single names.

## Full output

```

######## MSFT

== MSFT fill phi 0.0 (0 = mid, 1 = natural); return on debit per cycle
all          n 157 mean   -5.0% median   -2.2% win  46% <= -50%   2% worst  -826% best   +94%
IS           n 112 mean   -9.1% median   -4.8% win  41% <= -50%   3% worst  -826% best   +94%
OOS          n  45 mean   +5.1% median   +4.3% win  60% <= -50%   0% worst   -34% best   +74%
earnings     n  14 mean   -6.6% median   -3.6% win  50% <= -50%   7% worst   -56% best   +37%
no earnings  n 143 mean   -4.9% median   -2.2% win  46% <= -50%   1% worst  -826% best   +94%
sum of all cycles -7.92, top 5 +3.65, without top 5 -11.57
worst 5: 2020-05-01 -826%, 2020-04-24 -56% E, 2020-10-30 -50%, 2021-10-22 -47% E, 2023-07-21 -37% E
D alone, 3%/wk   CAGR / Sharpe / DD  -3.92% / -0.33 / -32.97% | IS  -9.10% / -0.64 / -32.97% | OOS   3.24% /  0.86 /  -2.62%
MSFT             CAGR / Sharpe / DD  15.23% /  0.62 / -37.56% | IS  22.52% /  0.79 / -37.56% | OOS   6.94% /  0.38 / -34.91%
MSFT + D 3%/wk   CAGR / Sharpe / DD  13.94% /  0.55 / -43.98% | IS  16.76% /  0.60 / -43.98% | OOS  11.02% /  0.49 / -36.56%
MSFT + D no-earn CAGR / Sharpe / DD  14.17% /  0.56 / -43.35% | IS  17.67% /  0.62 / -43.35% | OOS  10.41% /  0.48 / -36.13%

== MSFT fill phi 0.5 (0 = mid, 1 = natural); return on debit per cycle
all          n 157 mean   -7.6% median   -9.6% win  32% <= -50%   3% worst   -79% best  +251%
IS           n 112 mean   -9.6% median  -11.6% win  26% <= -50%   4% worst   -79% best  +251%
OOS          n  45 mean   -2.6% median   -0.8% win  49% <= -50%   0% worst   -43% best   +70%
earnings     n  14 mean  -18.2% median  -15.5% win  29% <= -50%  14% worst   -79% best   +22%
no earnings  n 143 mean   -6.5% median   -9.1% win  33% <= -50%   1% worst   -62% best  +251%
sum of all cycles -11.90, top 5 +4.73, without top 5 -16.63
worst 5: 2020-04-24 -79% E, 2020-03-06 -62%, 2020-10-30 -59%, 2021-10-22 -58% E, 2026-11-27 -43%
D alone, 3%/wk   CAGR / Sharpe / DD  -6.30% / -1.22 / -38.10% | IS  -9.67% / -1.69 / -34.26% | OOS  -1.76% / -0.40 /  -7.36%
MSFT             CAGR / Sharpe / DD  15.23% /  0.62 / -37.56% | IS  22.52% /  0.79 / -37.56% | OOS   6.94% /  0.38 / -34.91%
MSFT + D 3%/wk   CAGR / Sharpe / DD  10.88% /  0.47 / -46.30% | IS  14.27% /  0.55 / -46.30% | OOS   7.32% /  0.37 / -42.08%
MSFT + D no-earn CAGR / Sharpe / DD  11.81% /  0.50 / -44.15% | IS  16.09% /  0.60 / -44.15% | OOS   7.13% /  0.37 / -40.25%

######## AAPL

== AAPL fill phi 0.0 (0 = mid, 1 = natural); return on debit per cycle
all          n 178 mean   +4.8% median   +2.0% win  52% <= -50%   2% worst   -75% best  +116%
IS           n 131 mean   +2.9% median   -0.2% win  50% <= -50%   2% worst   -75% best  +116%
OOS          n  47 mean  +10.1% median   +6.7% win  57% <= -50%   0% worst   -35% best   +84%
earnings     n  12 mean  +23.7% median  +19.2% win  58% <= -50%   0% worst   -37% best   +85%
no earnings  n 166 mean   +3.5% median   +1.2% win  51% <= -50%   2% worst   -75% best  +116%
sum of all cycles +8.58, top 5 +4.28, without top 5 +4.29
worst 5: 2022-10-28 -75%, 2023-09-01 -58%, 2021-01-29 -50%, 2021-04-01 -49%, 2020-03-27 -43%
D alone, 3%/wk   CAGR / Sharpe / DD   3.43% /  0.89 /  -6.88% | IS   2.87% /  0.63 /  -6.88% | OOS   4.17% /  1.58 /  -1.54%
AAPL             CAGR / Sharpe / DD  24.90% /  0.88 / -33.43% | IS  28.05% /  0.91 / -31.31% | OOS  22.47% /  0.88 / -33.43%
AAPL + D 3%/wk   CAGR / Sharpe / DD  27.38% /  0.98 / -28.90% | IS  30.34% /  0.99 / -28.90% | OOS  25.13% /  1.04 / -28.37%
AAPL + D no-earn CAGR / Sharpe / DD  26.52% /  0.94 / -31.30% | IS  29.38% /  0.96 / -30.26% | OOS  24.42% /  0.98 / -31.30%

== AAPL fill phi 0.5 (0 = mid, 1 = natural); return on debit per cycle
all          n 178 mean   -0.9% median   -3.4% win  44% <= -50%   3% worst   -90% best   +79%
IS           n 131 mean   -2.9% median   -4.5% win  43% <= -50%   4% worst   -90% best   +79%
OOS          n  47 mean   +4.7% median   -1.1% win  49% <= -50%   0% worst   -42% best   +76%
earnings     n  12 mean  +15.8% median  +10.3% win  50% <= -50%   0% worst   -49% best   +76%
no earnings  n 166 mean   -2.1% median   -3.8% win  44% <= -50%   3% worst   -90% best   +79%
sum of all cycles -1.55, top 5 +3.50, without top 5 -5.06
worst 5: 2022-10-28 -90%, 2023-09-01 -62%, 2020-03-27 -52%, 2021-01-29 -51%, 2021-04-01 -51%
D alone, 3%/wk   CAGR / Sharpe / DD  -0.70% / -0.14 / -14.87% | IS  -3.07% / -0.59 / -13.79% | OOS   2.46% /  0.86 /  -2.34%
AAPL             CAGR / Sharpe / DD  24.90% /  0.88 / -33.43% | IS  28.05% /  0.91 / -31.31% | OOS  22.47% /  0.88 / -33.43%
AAPL + D 3%/wk   CAGR / Sharpe / DD  24.97% /  0.85 / -34.73% | IS  25.37% /  0.83 / -34.73% | OOS  26.18% /  0.96 / -33.01%
AAPL + D no-earn CAGR / Sharpe / DD  24.26% /  0.83 / -35.82% | IS  24.67% /  0.81 / -35.78% | OOS  25.48% /  0.91 / -35.82%

######## NVDA

== NVDA fill phi 0.0 (0 = mid, 1 = natural); return on debit per cycle
all          n 191 mean   -1.7% median   -2.7% win  45% <= -50%   3% worst   -63% best   +85%
IS           n 112 mean   -1.7% median   -4.4% win  41% <= -50%   3% worst   -63% best   +85%
OOS          n  79 mean   -1.6% median   +0.1% win  51% <= -50%   3% worst   -52% best   +77%
earnings     n  11 mean   -6.2% median  -30.4% win  27% <= -50%   9% worst   -52% best   +77%
no earnings  n 180 mean   -1.4% median   -2.3% win  46% <= -50%   2% worst   -63% best   +85%
sum of all cycles -3.21, top 5 +3.62, without top 5 -6.83
worst 5: 2022-08-26 -63%, 2022-03-11 -54%, 2022-04-01 -54%, 2024-04-12 -52%, 2024-11-15 -52% E
D alone, 3%/wk   CAGR / Sharpe / DD  -1.48% / -0.36 / -18.01% | IS  -1.54% / -0.38 / -13.51% | OOS  -1.40% / -0.33 /  -7.45%
NVDA             CAGR / Sharpe / DD  55.99% /  1.09 / -66.36% | IS  67.24% /  1.22 / -66.36% | OOS  43.95% /  0.95 / -50.17%
NVDA + D 3%/wk   CAGR / Sharpe / DD  54.69% /  1.06 / -68.33% | IS  64.66% /  1.18 / -68.33% | OOS  44.16% /  0.93 / -51.88%
NVDA + D no-earn CAGR / Sharpe / DD  55.65% /  1.07 / -69.15% | IS  65.14% /  1.17 / -69.15% | OOS  45.66% /  0.96 / -50.63%

== NVDA fill phi 0.5 (0 = mid, 1 = natural); return on debit per cycle
all          n 191 mean   -6.5% median   -7.1% win  39% <= -50%   5% worst   -64% best   +65%
IS           n 112 mean   -7.8% median  -10.0% win  33% <= -50%   4% worst   -64% best   +64%
OOS          n  79 mean   -4.6% median   -1.9% win  48% <= -50%   5% worst   -55% best   +65%
earnings     n  11 mean  -11.8% median  -33.9% win  27% <= -50%   9% worst   -55% best   +65%
no earnings  n 180 mean   -6.1% median   -6.2% win  40% <= -50%   4% worst   -64% best   +64%
sum of all cycles -12.35, top 5 +3.07, without top 5 -15.42
worst 5: 2022-03-11 -64%, 2022-08-26 -64%, 2022-04-01 -64%, 2024-11-15 -55% E, 2026-07-22 -55%
D alone, 3%/wk   CAGR / Sharpe / DD  -6.59% / -1.37 / -39.16% | IS  -7.64% / -1.76 / -28.13% | OOS  -5.22% / -0.97 / -16.47%
NVDA             CAGR / Sharpe / DD  55.99% /  1.09 / -66.36% | IS  67.24% /  1.22 / -66.36% | OOS  43.95% /  0.95 / -50.17%
NVDA + D 3%/wk   CAGR / Sharpe / DD  52.42% /  1.00 / -72.96% | IS  61.61% /  1.10 / -72.96% | OOS  42.87% /  0.89 / -55.03%
NVDA + D no-earn CAGR / Sharpe / DD  53.65% /  1.01 / -73.65% | IS  62.31% /  1.10 / -73.65% | OOS  44.71% /  0.92 / -53.30%

######## AMZN

== AMZN fill phi 0.0 (0 = mid, 1 = natural); return on debit per cycle
all          n 199 mean   +2.3% median   +0.7% win  51% <= -50%   1% worst   -64% best  +120%
IS           n 149 mean   +0.7% median   -1.3% win  49% <= -50%   1% worst   -64% best  +120%
OOS          n  50 mean   +7.0% median   +3.0% win  58% <= -50%   0% worst   -38% best  +115%
earnings     n  11 mean  +15.9% median  +12.3% win  64% <= -50%   0% worst   -38% best  +115%
no earnings  n 188 mean   +1.5% median   +0.5% win  51% <= -50%   1% worst   -64% best  +120%
sum of all cycles +4.49, top 5 +3.99, without top 5 +0.49
worst 5: 2022-01-14 -64%, 2023-09-15 -54%, 2020-04-09 -43%, 2022-03-11 -40%, 2022-10-28 -40%
D alone, 3%/wk   CAGR / Sharpe / DD   1.88% /  0.51 /  -4.67% | IS   0.94% /  0.24 /  -4.67% | OOS   3.11% /  1.04 /  -1.61%
AMZN             CAGR / Sharpe / DD  15.80% /  0.59 / -56.15% | IS  12.22% /  0.49 / -56.15% | OOS  21.18% /  0.75 / -30.88%
AMZN + D 3%/wk   CAGR / Sharpe / DD  17.52% /  0.64 / -54.48% | IS  13.28% /  0.52 / -54.48% | OOS  23.83% /  0.84 / -30.20%
AMZN + D no-earn CAGR / Sharpe / DD  16.91% /  0.62 / -54.82% | IS  12.98% /  0.51 / -54.82% | OOS  22.77% /  0.81 / -30.84%

== AMZN fill phi 0.5 (0 = mid, 1 = natural); return on debit per cycle
all          n 199 mean   -2.5% median   -3.8% win  43% <= -50%   2% worst   -68% best  +106%
IS           n 149 mean   -4.4% median   -4.5% win  41% <= -50%   2% worst   -68% best   +95%
OOS          n  50 mean   +3.1% median   -0.4% win  48% <= -50%   0% worst   -48% best  +106%
earnings     n  11 mean   +8.1% median   +6.9% win  64% <= -50%   0% worst   -48% best  +106%
no earnings  n 188 mean   -3.1% median   -3.9% win  41% <= -50%   2% worst   -68% best   +95%
sum of all cycles -5.00, top 5 +3.46, without top 5 -8.47
worst 5: 2022-01-14 -68%, 2023-09-15 -59%, 2020-04-09 -53%, 2026-07-29 -48% E, 2022-03-11 -48%
D alone, 3%/wk   CAGR / Sharpe / DD  -2.37% / -0.54 / -20.62% | IS  -5.34% / -1.15 / -18.96% | OOS   1.63% /  0.45 /  -3.09%
AMZN             CAGR / Sharpe / DD  15.80% /  0.59 / -56.15% | IS  12.22% /  0.49 / -56.15% | OOS  21.18% /  0.75 / -30.88%
AMZN + D 3%/wk   CAGR / Sharpe / DD  14.67% /  0.54 / -66.00% | IS   6.81% /  0.37 / -66.00% | OOS  26.44% /  0.82 / -35.15%
AMZN + D no-earn CAGR / Sharpe / DD  14.29% /  0.53 / -65.72% | IS   6.86% /  0.37 / -65.72% | OOS  25.42% /  0.79 / -35.63%

######## META

== META fill phi 0.0 (0 = mid, 1 = natural); return on debit per cycle
all          n 179 mean   +3.4% median   +2.6% win  57% <= -50%   2% worst   -67% best  +149%
IS           n 114 mean   +5.8% median   +4.6% win  61% <= -50%   4% worst   -67% best  +149%
OOS          n  65 mean   -0.8% median   +0.6% win  51% <= -50%   0% worst   -42% best   +71%
earnings     n  12 mean  +37.3% median  +20.5% win  83% <= -50%   0% worst   -42% best  +149%
no earnings  n 167 mean   +1.0% median   +2.3% win  55% <= -50%   2% worst   -67% best   +70%
sum of all cycles +6.10, top 5 +4.71, without top 5 +1.38
worst 5: 2022-09-09 -67%, 2022-11-04 -65%, 2022-03-11 -58%, 2020-04-03 -55%, 2021-07-16 -45%
D alone, 3%/wk   CAGR / Sharpe / DD   2.51% /  0.69 /  -4.55% | IS   4.83% /  1.07 /  -4.55% | OOS  -0.43% / -0.18 /  -3.94%
META             CAGR / Sharpe / DD  20.91% /  0.65 / -76.74% | IS  16.62% /  0.57 / -76.74% | OOS  27.68% /  0.81 / -34.21%
META + D 3%/wk   CAGR / Sharpe / DD  22.05% /  0.71 / -69.16% | IS  21.04% /  0.67 / -69.16% | OOS  24.21% /  0.77 / -32.01%
META + D no-earn CAGR / Sharpe / DD  21.07% /  0.67 / -72.96% | IS  18.57% /  0.61 / -72.96% | OOS  25.29% /  0.77 / -33.84%

== META fill phi 0.5 (0 = mid, 1 = natural); return on debit per cycle
all          n 179 mean   -2.4% median   -1.7% win  45% <= -50%   3% worst   -69% best  +138%
IS           n 114 mean   -1.3% median   -1.0% win  46% <= -50%   4% worst   -69% best  +138%
OOS          n  65 mean   -4.3% median   -3.0% win  43% <= -50%   0% worst   -44% best   +64%
earnings     n  12 mean  +29.4% median  +13.6% win  75% <= -50%   0% worst   -44% best  +138%
no earnings  n 167 mean   -4.7% median   -2.5% win  43% <= -50%   3% worst   -69% best   +56%
sum of all cycles -4.30, top 5 +4.12, without top 5 -8.42
worst 5: 2022-09-09 -69%, 2020-04-03 -68%, 2022-11-04 -67%, 2022-03-11 -67%, 2020-03-27 -58%
D alone, 3%/wk   CAGR / Sharpe / DD  -2.01% / -0.46 / -13.53% | IS  -1.22% / -0.22 / -11.58% | OOS  -3.04% / -1.03 /  -9.24%
META             CAGR / Sharpe / DD  20.91% /  0.65 / -76.74% | IS  16.62% /  0.57 / -76.74% | OOS  27.68% /  0.81 / -34.21%
META + D 3%/wk   CAGR / Sharpe / DD  19.61% /  0.62 / -79.57% | IS  16.28% /  0.56 / -79.57% | OOS  25.04% /  0.74 / -35.97%
META + D no-earn CAGR / Sharpe / DD  18.78% /  0.60 / -83.58% | IS  13.92% /  0.52 / -83.58% | OOS  26.44% /  0.75 / -37.90%

######## GOOGL

== GOOGL fill phi 0.0 (0 = mid, 1 = natural); return on debit per cycle
all          n 213 mean   +1.8% median   +0.1% win  50% <= -50%   3% worst   -83% best  +148%
IS           n 161 mean   +0.2% median   -1.3% win  49% <= -50%   4% worst   -62% best   +65%
OOS          n  52 mean   +7.0% median   +1.7% win  54% <= -50%   2% worst   -83% best  +148%
earnings     n  12 mean  +13.0% median   +1.5% win  50% <= -50%  17% worst   -83% best  +148%
no earnings  n 201 mean   +1.2% median   +0.1% win  50% <= -50%   2% worst   -62% best   +67%
sum of all cycles +3.90, top 5 +4.50, without top 5 -0.60
worst 5: 2026-10-21 -83% E, 2023-02-03 -62%, 2023-03-10 -59%, 2021-01-29 -58% E, 2022-10-28 -57%
D alone, 3%/wk   CAGR / Sharpe / DD   1.64% /  0.38 /  -8.91% | IS   0.26% /  0.08 /  -8.91% | OOS   3.48% /  0.80 /  -3.02%
GOOGL            CAGR / Sharpe / DD  23.00% /  0.79 / -44.32% | IS  20.08% /  0.71 / -44.32% | OOS  27.41% /  0.92 / -34.78%
GOOGL + D 3%/wk  CAGR / Sharpe / DD  24.37% /  0.84 / -41.43% | IS  20.29% /  0.73 / -41.43% | OOS  30.38% /  1.02 / -32.41%
GOOGL + D no-earn CAGR / Sharpe / DD  23.99% /  0.83 / -42.23% | IS  20.12% /  0.72 / -42.23% | OOS  29.71% /  0.98 / -31.34%

== GOOGL fill phi 0.5 (0 = mid, 1 = natural); return on debit per cycle
all          n 213 mean   -8.9% median   -9.1% win  35% <= -50%   5% worst  -100% best  +100%
IS           n 161 mean  -11.3% median  -11.0% win  31% <= -50%   6% worst  -100% best   +49%
OOS          n  52 mean   -1.4% median   -2.9% win  46% <= -50%   4% worst   -92% best  +100%
earnings     n  12 mean   -0.0% median   -6.9% win  50% <= -50%  17% worst   -92% best  +100%
no earnings  n 201 mean   -9.4% median   -9.1% win  34% <= -50%   4% worst  -100% best   +61%
sum of all cycles -18.97, top 5 +3.53, without top 5 -22.49
worst 5: 2023-02-03 -100%, 2026-10-21 -92% E, 2023-03-10 -75%, 2021-01-29 -69% E, 2023-05-26 -67%
D alone, 3%/wk   CAGR / Sharpe / DD -11.67% / -1.51 / -59.06% | IS -18.53% / -2.85 / -54.68% | OOS  -1.91% / -0.17 / -13.27%
GOOGL            CAGR / Sharpe / DD  23.00% /  0.79 / -44.32% | IS  20.08% /  0.71 / -44.32% | OOS  27.41% /  0.92 / -34.78%
GOOGL + D 3%/wk  CAGR / Sharpe / DD  18.27% /  0.60 / -58.68% | IS   4.12% /  0.31 / -58.68% | OOS  40.46% /  0.96 / -43.49%
GOOGL + D no-earn CAGR / Sharpe / DD  18.34% /  0.60 / -58.55% | IS   4.70% /  0.32 / -58.55% | OOS  39.62% /  0.94 / -44.30%

######## TSLA

== TSLA fill phi 0.0 (0 = mid, 1 = natural); return on debit per cycle
all          n 157 mean   +4.2% median   +2.2% win  55% <= -50%   2% worst   -62% best  +119%
IS           n 120 mean   +4.0% median   +1.9% win  53% <= -50%   2% worst   -62% best  +119%
OOS          n  37 mean   +4.7% median   +5.7% win  59% <= -50%   0% worst   -44% best   +61%
earnings     n  11 mean   -0.8% median  -21.6% win  45% <= -50%   9% worst   -62% best  +119%
no earnings  n 146 mean   +4.6% median   +2.8% win  55% <= -50%   1% worst   -57% best  +100%
sum of all cycles +6.61, top 5 +4.08, without top 5 +2.53
worst 5: 2023-10-13 -62% E, 2020-06-26 -57%, 2021-12-03 -51%, 2025-05-30 -44%, 2020-07-17 -43% E
D alone, 3%/wk   CAGR / Sharpe / DD   2.70% /  0.77 /  -4.50% | IS   3.62% /  0.84 /  -4.50% | OOS   1.53% /  0.70 /  -3.45%
TSLA             CAGR / Sharpe / DD  35.69% /  0.80 / -73.63% | IS  52.34% /  0.97 / -73.63% | OOS  16.84% /  0.56 / -53.77%
TSLA + D 3%/wk   CAGR / Sharpe / DD  38.37% /  0.85 / -64.37% | IS  58.83% /  1.06 / -64.37% | OOS  15.76% /  0.54 / -48.99%
TSLA + D no-earn CAGR / Sharpe / DD  38.26% /  0.85 / -65.62% | IS  58.47% /  1.05 / -65.62% | OOS  15.90% /  0.54 / -49.22%

== TSLA fill phi 0.5 (0 = mid, 1 = natural); return on debit per cycle
all          n 157 mean   +0.8% median   -0.4% win  49% <= -50%   2% worst   -67% best  +111%
IS           n 120 mean   +0.1% median   -2.7% win  48% <= -50%   2% worst   -67% best  +111%
OOS          n  37 mean   +3.1% median   +3.6% win  51% <= -50%   0% worst   -45% best   +58%
earnings     n  11 mean   -4.7% median  -22.3% win  45% <= -50%   9% worst   -67% best  +111%
no earnings  n 146 mean   +1.2% median   -0.3% win  49% <= -50%   1% worst   -61% best   +94%
sum of all cycles +1.20, top 5 +3.82, without top 5 -2.62
worst 5: 2023-10-13 -67% E, 2020-06-26 -61%, 2021-12-03 -53%, 2020-07-17 -50% E, 2025-05-30 -45%
D alone, 3%/wk   CAGR / Sharpe / DD   0.52% /  0.16 / -10.42% | IS   0.05% /  0.03 / -10.42% | OOS   1.14% /  0.47 /  -4.36%
TSLA             CAGR / Sharpe / DD  35.69% /  0.80 / -73.63% | IS  52.34% /  0.97 / -73.63% | OOS  16.84% /  0.56 / -53.77%
TSLA + D 3%/wk   CAGR / Sharpe / DD  36.71% /  0.82 / -69.51% | IS  54.50% /  1.00 / -69.51% | OOS  16.70% /  0.55 / -52.12%
TSLA + D no-earn CAGR / Sharpe / DD  36.74% /  0.82 / -70.40% | IS  54.51% /  1.00 / -70.40% | OOS  16.76% /  0.55 / -52.12%
```
