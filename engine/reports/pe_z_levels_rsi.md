# Buying at P/E z-score -2 / -3, alone and with an RSI crossover (2026-12-25)

Scripts: `experiments/pe_z_levels.py`, `experiments/pe_z_rsi.py` (run `pe_zscore.py` and `pe_reversal_fetch.py` first). z as in `pe_zscore.md`; S&P 500 members,
2013-01 to 2026-12. Entry = first month-end at the level (re-arms above -1), bought next close. Excess = minus the equal-weight members. No costs. t month-clustered.
Brackets: to 2019 | 2020+. "No Covid" drops entries of 2020-02-15..05-31.

## Verdict: level alone is mostly the Covid rebound; z <= -2.5 plus RSI(14) back above 30 is a one-month paper candidate

**Level alone, buy at once, 12 months:**

| z | all | no Covid |
|---|---|---|
| <= -2 | +5.4%, t 1.0 | -0.4%, t -0.2 |
| <= -2.5 | +13.6%, t 1.5 | +1.2%, t 0.6 |
| <= -3 | +20.1%, t 1.6 (n 145) | +2.7%, median -2.7%, t 1.0 (n 111) |

`pe_z_levels.py` prints larger t values (quarter means, equal-weighted): they overstate, use the ones here.

**With an RSI(14) crossover within 63 sessions, no Covid, 21 sessions held:**

| | RSI over its 14d EMA | RSI over 30 | RSI over 50 |
|---|---|---|---|
| z <= -2 | +0.1%, t 0.3 | +1.2%, t 1.7 | -0.3%, t -0.7 |
| z <= -2.5 | +0.9%, t 1.3 | **+3.5%, t 3.5, beats 66%** | +0.8%, t 1.3 |
| z <= -3 | +0.8%, t 1.0 | +3.2%, t 2.3 | +1.2%, t 1.6 |

- **z <= -2.5 + RSI over 30:** n 135, about 10 a year. 21d [+4.1 | +3.0], median +2.4%; 63d +3.8%, t 2.6 [+2.9 | +4.5]; 126d and 252d t 1.9 and 1.3, medians negative.
  Without the best 5% of trades +2.1%. Worst -36%. Positive in 11 of 13 entry years. Cross comes after a median 8 sessions, 3.3% below the price at the z signal.
- Neighbours: RSI 25 +4.7% (n 78), RSI 35 +2.2%, z -2.25 +2.6%, z -2.75 +2.9%, waiting 21 / 42 / 126 sessions +3.2 / +3.9 / +2.6%, one-off-proof P/E +3.6%.
- Control: the same RSI cross on stocks not cheap (z > -0.5): 0.0% (n 1,359). RSI alone does nothing.
- Best of the 12 level x crossover cells vs random stocks on the same dates: p 0.004.

## Limits

- The rule was picked after seeing both halves, so 2020+ is not a clean out-of-sample test. The p covers 12 cells at one horizon, not all of the day's P/E tests.
- Survivorship: 231 of 897 past members missing; a cheap stock that failed is the kind most likely to be absent, which would flatter this rule.
- Trades cluster in selloffs (135 trades in 66 months; 30 in 2018, 24 in 2026).
- 2026-12-24: at z <= -2.5 now YUM, KMB, MDT, ADSK; none has a fresh cross of 30 (KMB's was 57 sessions ago).

## Is it tradable? Account simulation (`experiments/pe_z_rsi_book.py`)

2013-02 to 2026-12, Covid included, sold after 21 sessions, 15 bp a side, max 100% invested.

| | CAGR | Sharpe | Max DD |
|---|---|---|---|
| SPY | +14.1% | 0.87 | -34% |
| 10% per trade, idle money in SPY | +17.7% | 1.03 | -34% |
| 20% per trade, idle money in SPY | +20.4% | 1.11 | -34% |
| 10% per trade, idle money in cash | +4.7% | 0.94 | -9% |

- 136 trades: mean +4.9%, median +4.0%, win 64%; vs SPY +3.4%, beats 62%. Worst -28%, best +54%. No position on 60% of days, 8% invested on average.
- Gain over SPY at 10% size about +3.2%/yr, monthly t 2.6, positive in 10 of 14 years, but uneven: 2016, 2025 and 2026 give most; 2024 -3.6%.
- Costs of 30 bp a side leave +17.4%. Stops at 10 / 15 / 20% change nothing (+17.4 to +17.6%) and do not cut the worst trade.
- Verdict: executable (large caps, end-of-day, low turnover); not proven. It inherits every limit above, chiefly rule choice after seeing the data and missing failed companies.

## Exits inside a hard 30-calendar-day limit (`experiments/pe_z_rsi_exits.py`)

138 closed trades, Covid included, 15 bp a side, minus SPY, month-clustered t, [to 2019 | 2020+].

| Exit | mean | win | worst | vs SPY |
|---|---|---|---|---|
| 5 sessions | +1.2% | 59% | -12% | +0.9%, t 2.7 [+1.1 / +0.6] |
| 10 sessions | +2.7% | 68% | -13% | +2.0%, t 3.2 [+1.5 / +2.4] |
| 15 sessions | +4.0% | 70% | -23% | +2.7%, t 3.8 [+2.6 / +2.7] |
| **30 calendar days (about 21 sessions)** | +5.1% | 66% | -28% | +3.6%, t 3.3 [+4.1 / +3.2] |
| target +10%, else day 30 | +3.4% | 67% | -28% | +2.2%, t 2.6 |
| RSI over 60, else day 30 | +4.0% | 67% | -28% | +2.8%, t 3.0 |
| stop -8%, else day 30 | +4.6% | 63% | -28% | +3.3%, t 3.2 |

- The gain builds steadily (vs SPY before costs: day 5 +1.2, day 10 +2.3, day 15 +3.0, day 20 +3.8%), then flattens (day 30 +4.1%). A 30-day cap loses little.
- Targets, RSI exits and stops all lower the mean; stops at the close do not cut the worst trade (it gapped). Simple time exit is best; 15 sessions is the calmer choice.
- Exit differences are small against the noise of 138 trades; the choice of exit is in-sample.
