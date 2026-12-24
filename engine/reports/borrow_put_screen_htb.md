# Borrow-stripped put screen on hard-to-borrow names, with real IBKR borrow fees: refuted (2026-12-24)

Script: `engine/experiments/borrow_put_screen_htb.py`. Output: `borrow_put_screen_htb.txt`. Rows: `_rows.csv`.
This follows up `borrow_put_screen.md`. That test was null on 9 mega caps, and its hard-to-borrow part was blocked because there was no fee history.

## Test
- **Universe:** all 203 names with cached full end-of-day chains (`chain_eod`), 2020-2026. These are 16:15 quotes; no 15:50 chains exist for these names. Spot is the 16:00 close.
- **Sample:** Fridays, expiration nearest 30 days (within 10 days either way). 55,206 rows, 53,431 of them with an IBKR fee from `engine.data.borrow()`.
- **Implied borrow:** from ATM put-call parity, b = r - q - ln(F/S)/T. Compared with that day's IBKR fee.
- **Three screens on the 5% OTM put:**
  - plain: IV on spot at the T-bill rate, minus RV20.
  - parity-stripped: Black-76 IV on the parity forward, minus RV20.
  - IBKR-stripped: Black-76 IV on F = S·e^((r−q−fee)T), minus RV20.
- **Trades:** each Friday, sell the richest fifth of puts at the bid and buy the cheapest fifth at the ask. Hold to expiration and settle on the raw close.
- **Rules:** holds that span a split are skipped. P&L is % of strike. In-sample (IS) is 2023 and earlier; out-of-sample (OOS) is 2024+.

## Result 1: the options market prices borrow, but only about half of the IBKR fee
| IBKR fee bucket | median fee | median parity-implied | median implied − fee | rank corr | n (names) |
|---|---|---|---|---|---|
| ≤1% | 0.3% | -0.5% | -0.8 | +0.03 | 47,490 (192) |
| 1-5% | 1.8% | 0.5% | -1.6 | +0.06 | 4,055 (109) |
| 5-20% | 8.0% | 2.2% | -5.5 | +0.17 | 1,647 (58) |
| 20-50% | 29.0% | 19.8% | -9.8 | +0.21 | 182 (23) |
| >50% | 60.6% | 34.2% | -44.1 | +0.32 | 57 (15) |

- Rows with a fee of 5% or more:
  - Rank correlation of fee vs parity-implied borrow is +0.28. Within a name it's +0.16 (median).
  - Stripping the fee moves the put's IV by a median 2.9 vol points with the IBKR fee, and 2.2 with the parity forward.
  - The mega-cap test moved it by only 0.12.
- The order is right, but the parity-implied borrow is about 0.3 to 0.7 times the IBKR fee. Three reasons, none separated here:
  - American puts on hard-to-borrow stock carry an early-exercise premium, which hides part of the borrow.
  - The 16:15 quotes don't line up with the 16:00 spot.
  - IBKR's rate is one broker's quote, and it runs higher than the market rate.

## Result 2: stripping the fee does not improve the screen
Fee ≥ 5% names; sell the richest fifth at the bid (P&L % strike):
| screen | IS median / win / ex-top-5% mean / 5th percentile | OOS median / win / ex-top-5% mean / 5th percentile |
|---|---|---|
| plain | +1.07 / 77% / +0.82 / -13.9 | +0.60 / 63% / -2.26 / -19.3 |
| parity-stripped | +0.73 / 81% / +0.78 / -12.0 | +0.17 / 62% / -2.46 / -18.9 |
| IBKR-stripped | +0.57 / 80% / +0.54 / -14.1 | +0.40 / 66% / -2.18 / -18.7 |

- **Buying the cheapest fifth at the ask:** loses in every version. Median -2 to -4.7%, win rate 21-27%, IS and OOS alike.
- **All names, and fee < 1% names:** the three screens are within 0.1 point of each other. Sell-top median +1.3%, but the ex-top-5% mean is negative (-0.1 to -0.6). That's the normal short-put profile: many small wins, a few large losses.
- **Selling the put on hard-to-borrow names only when IV is above RV20:**
  - The IBKR-stripped screen has the best tails. IS 5th percentile -8.8 vs -14.0 for every row; OOS -15.8 vs -18.3.
  - OOS it's still a loser outside the best 5%: ex-top-5% mean -1.68 vs -1.90.
  - Worst trade -44% in both.

## Verdict
**Refuted as a trade.** The real fee explains part of the rich puts on hard-to-borrow names: it moves IV about 3 points, and the market prices roughly half of the IBKR rate. Stripping it out does not pick better puts to sell or buy, IS or OOS. Selling puts on hard-to-borrow names loses outside the best 5% OOS under every screen.

Side finding: the IBKR fee filter trims the worst 5% a little. That's not enough to matter.

Limits: 16:15 end-of-day quotes, not 15:50. One broker's fee. Hard-to-borrow sample is small: 57 rows above a 50% fee, 378 sell-top trades.
