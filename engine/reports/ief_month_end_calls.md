# IEF month-end call spreads (List 6 #2): REFUTED

Script: `engine/experiments/ief_month_end_calls.py` (ThetaData 15:50 chains, 0 skips). Output in `ief_month_end_calls.txt`, rows in `ief_month_end_calls_rows.csv`.

## Test
The signal is from `tsy_month_end.md`: hold IEF over the month's last 3 sessions. There are 83 months from 2020 on.
- **Option entry:** buy at 15:50 on the 4th-last session, at the ask. Choices were a bare ATM call, or ATM against the next strike (+1, about +1.5%) or the one after (+2).
- **Option exit:** sell at 15:50 on the last session, at the bid. The expiry is the first one at least 7 days after month-end, a median of 11 days to expiry. $0.65/contract.
- **Comparison:** IEF shares at the same initial net delta (Black-Scholes from mid IV), 15:50 to 15:50.

## Result (% of delta notional per month, summed)
| structure | median opt | median shares | median opt - shares | win (opt > shares) | sum opt - shares (IS / OOS) |
|---|---|---|---|---|---|
| bare ATM call (delta 0.50, debit 1.1% of delta notional) | -0.41 | +0.19 | -0.35 | 7% | -43 / -16 |
| ATM / +1 strike (delta 0.33) | -0.84 | +0.19 | -0.75 | 4% | -436 / -33 |
| ATM / +2 strike (delta 0.35) | -0.84 | +0.19 | -0.75 | 1% | -193 / -31 |

- IEF's monthly move over 3 days is about 0.2%. Option theta plus crossing the spread costs 0.4-0.8% of delta notional per trade.
- The spread sums are dominated by a few months where the net delta was tiny, with a worst of -207. The medians show the same answer.
- **Capital:** the option ties up 1.1-1.5% of delta notional against 100% for shares. The saved capital is worth less than the roughly 0.5% per month it costs.
  - Shares on margin or Treasury futures, ZN at about 2% margin, give the same capital relief at about 2 bp a side.

## Verdict
REFUTED. Options lose to shares in about 95% of months, in IS and OOS alike. If the month-end signal is used at all, use IEF shares or ZN futures.
