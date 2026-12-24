# CRCL (Circle): wheel / covered calls, crypto and USDC signals, pair vs COIN (2026-12-24)

Script `engine/experiments/crcl_three.py`, full output `crcl_three.txt`. CRCL listed 2025-06-05, so the whole history
is ~390 sessions: IS = 2025 (Jun-Dec), OOS = 2026. One short history and few regime changes: every result here is thin.

New data: CRCL 15:50 option chains (ThetaData `chain_at`, 2025-06-05..2026-12-22, `engine/.cache/chain_1550/CRCL`),
USDC circulating supply (DefiLlama `stablecoins.llama.fi/stablecoin/2`, `engine/.cache/usdc_supply_20261224.csv`).

## 1. Options income (wheel, covered calls): refuted

~30 DTE (21-45), sold at the 15:50 bid, delta from Black-Scholes on the 15:50 mid, quotes wider than 50% of mid skipped
(stale bids such as 0.04 / 3.95 in holiday weeks), settled on the expiry close, cash 4%/yr.

| rule (from 2025-06-09) | total | 2025 | 2026 | without best 5 days | max DD | corr stack | stack Sharpe 3.03 + 10% of it |
|---|---|---|---|---|---|---|---|
| CRCL hold | -56.7% | -26.4% | -41.2% | -86.8% | -84.5% | | |
| wheel, 0.15-delta puts | -47.8% | -39.1% | -14.2% | -71.4% | -57.8% | 0.15 | 2.59 |
| wheel, 0.25-delta puts | -51.3% | -39.1% | -20.0% | -72.5% | -61.4% | 0.17 | 2.55 |
| wheel, 0.35-delta puts | -52.8% | -37.3% | -24.8% | -72.6% | -64.0% | 0.17 | 2.54 |
| covered call 0.20 | -42.5% | -20.5% | -27.8% | -73.9% | -71.5% | 0.15 | 2.57 |
| covered call 0.30 | -39.9% | -20.8% | -24.1% | -68.1% | -65.8% | 0.17 | 2.60 |

- Premium is rich (median 1.9-3.1% of the book per ~30-day cycle) but the median ATM put bid-ask is 15.7% of mid
  (IS 20.4%, OOS 14.1%), and CRCL fell more than the premium in 7 of 19 cycles (worst -34%).
- The wheel's damage is one cycle: put assigned 2025-08-15 after a -33% month, then 0.20-delta calls under a falling
  stock for 6 months. Premium only cushions a falling stock; it beats holding in both halves only because CRCL fell.
- Adding any variant at 10% lowers the stack's Sharpe (3.03 to 2.54-2.60).

## 2. Crypto / USDC signals (long CRCL next session when on, else cash, 5 bps per switch)

| rule | total | 2025 | 2026 | Sharpe IS / OOS | without best 5 | max DD |
|---|---|---|---|---|---|---|
| CRCL hold (from 2025-06-06) | -44.0% | -4.7% | -41.2% | 0.50 / -0.11 | -84.2% | -84.5% |
| BTC 1d momentum > 0 | -69.8% | -42.2% | -47.7% | -0.81 / -0.91 | -87.3% | -79.4% |
| BTC 5d momentum > 0 | -43.9% | -28.0% | -22.0% | -0.26 / -0.25 | -76.3% | -63.5% |
| BTC 20d momentum > 0 | -37.3% | -45.6% | +15.2% | -1.29 / 0.53 | -72.0% | -61.9% |
| USDC 7d growth > 0 | +99.8% | +20.2% | +66.2% | 0.79 / 1.14 | -34.8% | -44.5% |
| USDC 28d growth > 0 | +109.3% | +8.6% | +92.7% | 0.64 / 1.32 | -36.2% | -60.9% |

BTC momentum: refuted (loses to holding in both halves except 20d OOS, which loses IS).

USDC supply robustness (placebo p = share of 300 circular shifts of the on/off series that do as well):

| | lag 1 total | placebo p | lag 2 total | placebo p | worst 10 days dodged | best 10 days kept |
|---|---|---|---|---|---|---|
| CRCL USDC 7d > 0 | +99.8% | 0.04 | -8.4% | 0.40 | 6/10 | 6/10 / 5/10 |
| CRCL USDC 28d > 0 | +109.3% | 0.06 | +97.4% | 0.06 | 4/10 / 5/10 | 9/10 |
| COIN 2021+ USDC 28d > 0 | -46.0% vs hold -67.4% | 0.53 | -13.0% | 0.35 | 7/10 | 4/10 |

- 7d: the edge disappears with one more day of lag (DefiLlama's stamp may be end of day UTC), so it is timing noise or a leak.
- 28d: survives the extra lag on CRCL, keeps 9 of the 10 best days, and earns by sitting out long weak stretches rather
  than dodging crash days. On COIN (5.7 years, same USDC exposure) it loses to holding in 2023 (-370 pt: USDC shrank while
  crypto rallied), 2024 and 2025 and wins only in the bear years 2022 and 2026: a bear-regime filter, not a USDC edge.
- Next-day correlation with CRCL returns: btc1 -0.06 / -0.08, btc5 0.05 / 0.02, usdc28 -0.02 / 0.14 (IS / OOS).

**Verdict: lead only, not tradable.** CRCL-specific, ~one regime change, placebo p 0.06, fails on COIN. Paper-track
"hold CRCL only while USDC 28d supply growth > 0" before any money.

## 3. Pair CRCL vs COIN (beta-hedged residual): refuted

Beta CRCL on COIN median 0.99, correlation 0.66. Grid L {1,3,5} x k {0.5,1,1.5} x reversion / momentum, 10 bps per
unit change per leg, borrow 10%/yr short CRCL, 1%/yr short COIN. IS-best (L1 k1.5 momentum, IS Sharpe 2.33) scores
OOS Sharpe -0.58; the grid's median OOS Sharpe is -0.35; the 5 best days carry every positive cell (all cells negative
without them).

## Not checked

Earnings-event options on CRCL, CRCL vs the 2y Treasury yield (reserve income), USDT supply, borrow cost history.

**Follow-up (2026-12-24):** the USDC 28d lead is downgraded to refuted in [crcl_usdc.md](crcl_usdc.md): one IPO spell
carries the on-gain, the window is fragile (42d -44%), and it is a 2025-26 crypto-bear filter (same rule on COIN, HOOD,
MSTR wins since 2025-06, loses 2023 by 63-370 pt).
