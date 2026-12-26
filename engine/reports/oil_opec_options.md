# OPEC+ meeting days: USO long straddle vs short iron fly: refuted (2026-12-26)

Script: `engine/experiments/oil/opec_options.py`. Raw output: `oil_opec_options.txt`. Data: USO option chains at 15:50
(`engine/.cache/chain_1550/USO/`, fetched for this study).

## Events
51 OPEC / OPEC+ ministerial meetings, eight-country voluntary-cut calls and JMMC meetings, 2020-06..2025, listed in the script
**from memory of OPEC press releases: dates unverified**, 2026 left out. A weekend meeting counts from the next session.

## Trade
Enter 15:50 on the last session before the meeting, exit 15:50 on the first session on/after it (variant: one session later).
Nearest expiration after the exit, ATM strike. Long straddle buys at the ask and sells at the bid; short iron fly sells the straddle
at the bid and buys wings 1.0x / 1.5x the implied move away at the ask. $0.65 per contract per leg. Control: the same trade over
every other session pair (3,190 pairs). IS = 2020-2023 (34 events), OOS = 2024-2025 (17).

## Result (exit on/after the meeting, % of spot per trade)

| trade | window | OPEC median | OPEC hit | control median | control hit |
|---|---|---|---|---|---|
| long straddle | IS | -0.56% | 26% | -0.56% | 19% |
| long straddle | OOS | -1.06% | 12% | -0.66% | 19% |
| short iron fly 1.0x | IS | -0.47% | 9% | -0.43% | 1% |
| short iron fly 1.0x | OOS | -0.68% | 24% | -0.64% | 3% |
| short iron fly 1.5x | IS | -0.35% | 26% | -0.35% | 8% |
| short iron fly 1.5x | OOS | -0.53% | 35% | -0.57% | 11% |

- OPEC days move a bit more than normal days relative to price: realized / per-session implied move median 0.87 vs 0.79 control
  (weekday 0.52 vs 0.44, weekend 0.50 vs 0.42 on the to-expiry measure). The market already prices most of it, and moves stay
  below implied.
- Both sides lose on almost every trade, OPEC or not: a one-session round trip through USO's bid/ask costs about 0.4-0.6% of spot,
  more than either the vol premium or the extra OPEC move.
- Long straddle wins come from a handful of events (2021-07-18, 2025-04-03 tariff day, 2023-10-04, 2023-04-02 surprise cut);
  without the top 5 the OPEC mean is -0.79% IS / -1.50% OOS. Holding one more session is worse for both.

## Verdict
**Refuted** in both directions. No extra OPEC move to buy, and selling it can't beat the spread. Iron fly per-max-risk numbers in
the .txt are distorted by tiny risk denominators (wing ≈ credit); the % of spot rows are the ones to read.
