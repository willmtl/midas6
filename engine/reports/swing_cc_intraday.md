# 1-2 DTE 0.20-delta covered calls on the 4% day pullback10 trades, timed on 1h/4h bars (2026-12-22)

**Current rule (2026-12-22):** at a 1h bar close, sell the 1-2 session call at the higher of the 0.20-delta strike and
the strike nearest spot +5% when the last 2 1h bars closed green and the bid >= 0.8% of spot, or when the 1h RSI(14) > 78.
No earnings before expiry, one call at a time, ITM at expiry: buy back at 15:50. IS +35.5, OOS +2.8, worst trade -1.5
(see "hybrid strike" at the end).

Scripts: `experiments/swing_wheel/swing_cc_fetch.py` (data), `swing_cc_intraday.py` (signal grid, `swing_cc_intraday.txt`),
`swing_cc_robust.py` (neighbours, per year, combined rule, `swing_cc_robust.txt`).

Setup: 160 trades (2020-03+, +20% target, 21 sessions, no stop), 156 with 5m bars (IS 2020-23: 112, OOS 2024+: 44).
Real ThetaData 5m NBBO. Call sold at the bid at a 1h bar close (10:30..15:30), nearest expiry 1-2 sessions out,
BS delta (IV from mid) nearest 0.20. Held to expiry (intrinsic) or bought back at the 15:55 ask on the exit day.
One short call at a time. Baseline: IS big-win share (>= +15%) 52%, worst trade -28.1; OOS 50%, -12.0.

## Result
- Selling on every bar or on most 1h/4h signals alone (RSI>70, MACD fading, EMA+2 ATR, BB, shooting star, h4 RSI,
  day >= +3%, trade up >= 10%) loses 0.2-1.2% per call and cuts big wins (always 10:30: IS -138 pt, big 52% -> 40%).
- A rich bid alone (any bar, bid >= X% of spot) is mostly negative too. The 1h pattern and the rich bid together work.
- Rule: at a 1h bar close, after 2 green 1h bars, sell the 1-2 DTE 0.20-delta call only if its bid >= 0.7% of spot;
  or, with no bid filter, when 1h RSI > 78. One call at a time.

| split | trades | calls | sum (pt of trade return) | big-win share | worst trade |
|---|---|---|---|---|---|
| IS 2020-23 | 112 | 64 | +31.8 | 52% -> 51% | -28.1 -> -27.3 |
| IS 2021-23 (ex-2020) | 54 | 26 | +10.8 | 31% -> 30% | -28.1 -> -27.3 |
| OOS 2024+ | 44 | 15 | +4.5 | 50% -> 50% | -12.0 -> -12.0 |


Earnings excluded (skip a sale when an EODHD report date falls between the sale session and 2 sessions later; 14 of
the 60 "2 green + 0.7%" calls had one):

| split | calls | sum | big-win share | worst trade |
|---|---|---|---|---|
| IS 2020-23 | 58 | +32.5 | 52% -> 52% | -28.1 -> -27.3 |
| IS 2021-23 | 21 | +12.2 | 31% -> 31% | -28.1 -> -27.3 |
| OOS 2024+ | 7 | +2.9 | 50% -> 50% | -12.0 -> -12.0 |

The gain is not an earnings premium; skipping earnings also stops the one big-win loss (LRCX 2022-10-10).
So the live rule skips earnings windows.

- Most hurt trades (with earnings): LRCX 2022-10-10 +17.6 -> +13.4, SNPS 2026-07-30 +20.0 -> +15.5, LOW 2020-03-17 +20.0 -> +17.0.
- Legs alone: 2 green + bid >= 0.7%: IS n 49 +26.9 (worst call -4.5), OOS n 11 +4.1. RSI>78: IS n 15 +4.9, OOS n 4 +0.4.
- Plateau: 2 green with bid 0.6/0.7/0.8% and 3 green with 0.6-0.8% are positive in both halves; 0.5% is negative.
- Per year (2 green + 0.7%): 2020 +19.8, 2021 +1.5, 2022 +4.7, 2023 +0.9, 2025 +7.1, 2026 -3.0.

## Caveats
- Small: about 1 call per 2-3 trades; OOS 15 calls. 2020 makes ~60% of the IS gain; 2026 alone is negative.
- Earnings dates are EODHD's current history (copied cache), not point-in-time.
- Cash-settled shortcut: ITM at expiry booked as intrinsic, shares kept; early assignment ignored.
- Effect on the live stack not tested. Supersedes the "refuted" verdict of swing_calls.md only for this narrow rule.

## How big must the 2 green bars be? (`swing_cc_size.py`, `swing_cc_size.txt`)
No minimum: a bar is green when close > open. Calls of "2 green + bid >= 0.7%", earnings skipped, split by the 2-bar
move (close / close 2 bars before - 1, overnight gap included; 4 OOS calls in the first 2 bars of a trade have no move):

| 2-bar move | IS n | IS sum | worthless | OOS n | OOS sum |
|---|---|---|---|---|---|
| < 0.5% (incl. negative: gap down, then 2 green) | 8 | +7.3 | 100% | 2 | +1.4 |
| 0.5-1% | 5 | +4.9 | 100% | 0 | |
| 1-2% | 2 | +1.6 | 100% | 1 | +1.1 |
| 2-3% | 5 | +4.8 | 100% | 0 | |
| > 3% | 22 | +8.1 (worst call -3.0) | 77% | 0 | |

Median move 2.3%. Below 3% every call expired worthless; above 3% calls get hit sometimes but still pay on net,
so a size cap would cut profit (-8.1 pt IS). Keep no size filter.

Big bursts (> 3%) by bid: 0.7-1.0%: n 18, +1.4, 72% worthless, worst call -3.0; 1.0-1.5%: n 3, +3.2, all worthless;
>= 1.5%: n 1, +3.5. After a > 3% burst a bid under 1% is roughly break-even with the only losing calls. Requiring
bid >= 1% there would cut the tail for -1.4 pt IS, but has 4 calls and no OOS case: noted, not adopted.

## Settlement realism and neighbours (`swing_cc_assign.py`, `swing_cc_assign.txt`)
The rule above (earnings skipped) under three settlements. "wc" = worst change of one trade's return.

| settlement / variant | IS n | IS sum | big | wc | OOS n | OOS sum | big | wc |
|---|---|---|---|---|---|---|---|---|
| cash shortcut (above) | 58 | +32.5 | 52->52% | -3.0 | 7 | +2.9 | 50->50% | -0.8 |
| physical: shares called away at the strike | 58 | -1.9 | 52->49% | -14.5 | 7 | -5.3 | 50->48% | -5.9 |
| buy back ITM at the 15:50 ask on expiry day | 58 | +24.1 | 52->51% | -5.3 | 7 | +2.7 | 50->50% | -0.7 |
| buyback, bid >= 0.6% | 79 | +7.1 | 52->51% | -11.4 | 13 | -1.6 | 50->48% | -5.7 |
| buyback, bid >= 0.8% | 46 | +34.9 | 52->52% | -2.4 | 6 | +2.1 | 50->50% | -0.7 |
| buyback, RSI > 75 | 82 | +12.2 | 52->52% | -5.3 | 15 | +0.7 | 50->50% | -2.7 |
| buyback, RSI > 80 | 52 | +22.2 | 52->51% | -5.3 | 6 | +3.5 | 50->50% | 0.0 |
| buyback, RSI leg off | 43 | +19.6 | 52->51% | -5.3 | 3 | +2.5 | 50->50% | 0.0 |
| buyback, 3 green bars | 41 | +14.0 | 52->51% | -5.3 | 6 | +2.2 | 50->50% | -0.7 |

- Letting the shares get called away kills the overlay: the trade loses the rest of its run (the +20% target).
  The edge needs the shares kept: buy back an ITM call before the close on expiry day.
- Final rule: 2 green 1h bars and 0.20-delta 1-2 DTE call bid >= 0.8% of spot, or 1h RSI > 78; earnings windows
  skipped; ITM on expiry day -> buy back at 15:50. IS +34.9 / OOS +2.1, big-win share unchanged in both, worst single
  trade change -2.4. 0.6% is the cliff (OOS negative), so 0.8% keeps a margin.
- Stack effect: simulated below (`swing_cc_stack.py`).

## Early assignment and RSI-leg timing (`swing_cc_early.py`, `swing_cc_early.txt`)
- Early assignment: no call of the final rule had an ex-dividend date inside its window with the call ITM at the close
  before (Polygon dividends). Booked as assigned it would end the trade at the strike; zero cases, so IS +34.9 /
  OOS +2.1 unchanged. The other early-exercise trigger (deep ITM, no extrinsic) is covered by the 15:50 buyback.
- RSI > 78 leg alone (19 calls, cash shortcut): by sale hour 10:30 n 11 +2.4 (worst -0.8), 11:30 n 4 +1.7,
  12:30 n 3 +1.1, 13:30 n 1 +0.2; by trade session 3: +0.8, 4: +0.9, 5+: n 15 +3.6. Positive everywhere, too few
  calls to justify a timing filter: none added.

## Inside the live stack (`swing_cc_stack.py`, `swing_cc_stack.txt`)
stack_sleeve.py (stack_equity.csv + pullback10 sleeve funded from the stack), with the final rule's call P&L added to
each trade's daily path from the settle day on (38 trades with calls, +37.0 pt summed). CAGR % / Sharpe / max DD %:

| stack + sleeve | full 2020-03.. | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| base (mid), w20% S5 | 45.95 / 2.41 / -10.98 | 48.78 / 2.58 / -5.95 | 42.36 / 2.21 / -8.89 |
| + calls | 46.01 / 2.42 / -10.98 | 48.86 / 2.58 / -5.95 | 42.39 / 2.21 / -8.89 |
| base (mid), w30% S5 | 46.99 / 2.43 / -10.98 | 50.11 / 2.58 / -6.04 | 43.06 / 2.24 / -8.89 |
| + calls | 47.08 / 2.43 / -10.98 | 50.23 / 2.59 / -6.04 | 43.11 / 2.24 / -8.89 |
| take 4x wait, w50% S10 (6 more rows in the txt) | 48.01 / 2.42 / -10.98 | 51.00 / 2.54 / -6.75 | 44.24 / 2.26 / -9.19 |
| + calls | 48.17 / 2.43 / -10.98 | 51.26 / 2.55 / -6.65 | 44.26 / 2.26 / -9.19 |

Every stack x sleeve row: CAGR +0.02..+0.26 pt, Sharpe equal or +0.01, max DD equal or slightly smaller, in both
halves. Does not decrease profit anywhere; the gain is small (the sleeve holds each trade at 4-6% of the account).
Caches: stack_equity.csv, earnings, dividends, fred, bars copied from other worktrees (EODHD daily quota of 100,000 used up on 2026-12-22: HTTP 402; the key is valid).

## Can the rule do better? (`swing_cc_better.py`, `swing_cc_better2.py`; buyback settlement, earnings skipped; sum of trade-return changes in pt, worst change of one trade)

Strike delta x bid floor (same 1h timing):

| variant | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|
| rule: 0.20, bid >= 0.8% | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| 0.10, bid >= 0.8% | 23 | +14.7 | 0 | 5 | +1.7 | 0 |
| 0.15, bid >= 0.8% | 24 | +17.0 | 0 | 5 | +0.9 | -0.7 |
| 0.25, bid >= 0.8% | 81 | +37.6 | -11.7 | 14 | -7.0 | -6.9 |
| 0.25, bid >= 1.0% | 54 | +40.6 | -11.7 | 6 | +1.1 | -1.3 |
| 0.30, bid >= 1.0% | 87 | +53.9 | -7.6 | 14 | -12.0 | -8.6 |
| 2-green leg 0.20, RSI leg 0.30 | 46 | +37.7 | -2.4 | 6 | -2.0 | -2.4 |

Higher delta wins IS, loses OOS and cuts single trades by up to 14 pt. 0.10 never hurt a trade (half the gain).

Extra sale legs on top of the rule: none adds. With a bid floor they almost never fire outside the rule`s own sales
(h1 RSI > 70, h4 RSI > 70/75, day >= +3%, EMA20 + 2 ATR, BB upper: IS +34.9..+35.4, OOS +2.1, same calls). Legs that do
add calls cut profit: 1 green + bid >= 1.0% IS +28.3; 3 green + bid >= 0.6% IS +15.3 / OOS +0.6; h4 2 green + bid >= 0.8%
IS +16.3 (worst change -11.5); day >= +5% any bid IS -21.5 (big share 52 -> 49%); any bar bid >= 1.5% IS +29.0.

Verdict: the 0.20-delta rule stays. It sells about every third trade; the other sale moments tested give the premium back.

## Where the rule makes its money (`swing_cc_anatomy.py`, `swing_cc_anatomy.txt`; the 52 calls of the final rule, buyback
settlement, P&L in pt of the trade)

**The 2-green-bars leg is the rule: 33 calls, +32.3 pt, 94% expired worthless. The RSI > 78 leg adds only +4.7 on 19 calls.**

| leg | calls | sum | mean | worst | expired worthless |
|---|---|---|---|---|---|
| 2 green 1h bars + bid >= 0.8% | 33 | +32.3 | +0.98 | -2.40 | 94% |
| 1h RSI > 78 | 19 | +4.7 | +0.25 | -0.72 | 84% |

- The money comes from high-volatility stretches: the strike is > 6% above spot in 22 of the 52 calls (+17.6), mostly
  March 2020 and XPEV 2022. While the trade is still below its entry (12 calls, +14.2) no call lost.
- Calls sold when the trade was up 10-15% made least (11 calls, +1.2, worst -2.4).
- Sale hour: all positive; the 14:30 bar best (6 calls, +1.35 mean, none lost).
- 1 vs 2 sessions to expiry: both positive (11 calls +0.81 mean / 41 calls +0.68). Taking the 2-session expiry when both
  are listed: identical result.
- OOS 2024+ is thin because implied vol was low: 6 calls, +0.35 mean.
- So the 2-green leg is the signal to keep; the RSI leg can be dropped at small cost (RSI leg off, 0.7% floor: IS +19.6
  / OOS +2.5, settlement table above).

Call spread instead of a bare call (`swing_cc_spread.py`, `swing_cc_spread.txt`): buy a further call (delta 0.05 or 0.10)
at the ask with each sale.

| short / long delta, bid floor | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|
| bare 0.20, 0.8% (rule) | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| spread 0.20/0.05, 0.8% | 46 | +21.2 | -2.6 | 6 | +0.2 | -0.8 |
| spread 0.20/0.10, 0.8% | 46 | +9.1 | -4.5 | 6 | -5.2 | -2.8 |
| bare 0.25, 1.0% | 54 | +40.6 | -11.7 | 6 | +1.1 | -1.3 |
| spread 0.25/0.05, 1.0% | 54 | +21.7 | -12.4 | 6 | -0.7 | -1.4 |
| bare 0.35, 1.2% | 114 | -43.7 | -16.5 | 14 | -20.4 | -9.2 |
| spread 0.35/0.05, 1.2% | 114 | -81.4 | -16.8 | 14 | -25.7 | -9.5 |

The long call costs more than the tail it saves and does not let a higher delta through. Refuted.

## Covered calls: one call at the target, and refinements of the rule (2026-12-22)

**One call per trade at the target** (`swing_cc_target.py`, `swing_cc_target_hold.py`): sell one call at the 15:50 bid on the entry day, strike nearest at or above entry x (1 + m), first expiry after 21 sessions. Bought back at the 15:55 ask on the exit day, or held to expiry. Sum of trade-return changes, pt:

| Strike | IS buy back | OOS buy back | IS hold | OOS hold |
|---|---|---|---|---|
| +10% | -347 | -138 | -329 | -128 |
| +15% | -228 | -76 | -207 | -67 |
| +20% | -137 | -31 | -119 | -11 |
| +25% | -82 | -13 | -96 | +23 |

The losses all come from trades that hit the +20% target (IS 47 trades, -372 pt at +10%). The other trades gain only +25 to +37 pt. A one-month call caps the winners that make the strategy. Refuted.

**Refinements of the rule** (`swing_cc_better3.py`, buyback settlement):

| Variant | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|
| rule (bid >= 0.8%) | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| skip when trade up >= 15% | 40 | +31.1 | -2.4 | 6 | +2.1 | -0.7 |
| skip when trade up >= 10% | 30 | +29.2 | 0.0 | 5 | +2.8 | 0.0 |
| skip when trade up >= 5% | 20 | +22.5 | 0.0 | 2 | +0.8 | 0.0 |
| trade below entry: bid >= 0.4% | 85 | +32.0 | -3.7 | 20 | +3.6 | -1.7 |
| trade below entry: bid >= 0.6% | 55 | +34.4 | -3.7 | 8 | +3.4 | -0.7 |
| skip up >= 10% + below entry 0.6% | 39 | +28.7 | -3.7 | 7 | +4.1 | 0.0 |

Nothing beats the rule in-sample. **Skip sales once the trade is up >= 10%** is the safe variant: no trade ever loses money to a call (worst change 0.0 IS and OOS), for -5.7 pt IS. A lower bid floor while the trade is below entry adds calls but not profit.

## Covered calls: early buyback when the stock rises but the call is still in profit (2026-12-22)

`swing_cc_defend.py`: for each call the rule sells, check every 5m bar after the sale until 15:50 on the expiry day (or the trade's exit day, if earlier). Buy the call back at the ask once the trigger fires and the ask is still below the sale bid. Real ThetaData 5m quotes for every session the call is open. Sum of trade-return changes, pt:

| Trigger | IS sum | OOS sum | Closed early | Worst change |
|---|---|---|---|---|
| rule (hold) | +34.9 | +2.1 | 0 | -2.4 |
| stock up >= 1% | +25.0 | +1.0 | 33 | -2.4 |
| stock up >= 2% | +25.9 | +1.1 | 24 | -2.4 |
| stock up >= 3% | +28.1 | +1.2 | 19 | -2.4 |
| stock up >= 4% | +30.9 | +0.9 | 13 | -2.4 |
| stock 33% of the way to the strike | +22.4 | +0.1 | 33 | -2.4 |
| stock 50% of the way | +24.5 | +0.7 | 30 | -2.4 |
| stock 75% of the way | +31.6 | +0.7 | 14 | -2.4 |

Every trigger lowers profit IS and OOS, and none improves the worst trade: the losing calls go ITM without a window where they are still in profit. Most calls that are closed early would have expired worthless anyway, so the buyback only pays the ask spread and the remaining time value. Refuted: hold to expiry.

## Covered calls: higher delta with the skip-when-up filter (2026-12-22)

`swing_cc_better4.py`, buyback settlement. Does skipping sales once the trade is up rescue the 0.25/0.30 deltas? Sum of trade-return changes, pt:

| Delta | Bid floor | Skip when up >= | IS sum | IS worst change | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|
| rule 0.20 | 0.8% | - | +34.9 | -2.4 | +2.1 | -0.7 |
| 0.25 | 0.8% | - / 10% / 5% | +37.6 / +33.5 / +29.5 | -11.7 | -7.0 / -4.5 / -2.3 | -6.9 / -6.9 / -2.6 |
| 0.25 | 1.0% | - / 10% / 5% | +40.6 / +31.5 / +23.9 | -11.7 | +1.1 / +1.8 / -0.2 | -1.3 |
| 0.30 | 0.8% | - / 10% / 5% | +26.0 / +16.4 / +31.2 | -13.9 | -25.4 / -23.8 / -6.4 | -10.3 / -10.3 / -3.0 |
| 0.30 | 1.0% | - / 10% / 5% | +53.9 / +42.6 / +43.6 | -7.6 / -7.6 / -5.2 | -12.0 / -8.2 / -3.8 | -8.6 / -8.6 / -4.5 |

No. The skip removes calls but not the big losers: the worst change stays -11.7 at 0.25 and -7.6/-5.2 at 0.30. Higher-delta losses come from calls sold early in the trade, not near the target. The extra in-sample profit at 0.30/1.0% does not survive OOS. The 0.20 rule stands.

## Covered calls: bid floor on the RSI leg, IV/RV gate, and the full check of skip-when-up-10% (2026-12-22)

**RSI-leg bid floor and IV/RV gate** (`swing_cc_better5.py`, buyback settlement):

| Variant | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|
| rule | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| RSI leg bid >= 0.4% | 39 | +33.9 | -2.4 | 3 | +2.4 | 0.0 |
| RSI leg bid >= 0.6..1.0% | 31 | +30.4 | -2.4 | 2 | +1.9 | 0.0 |
| green leg IV >= 0.8 x 1h RV | 41 | +26.5 | -3.8 | 6 | +2.1 | -0.7 |
| green leg IV >= 1.0 x RV | 30 | +21.8 | -0.2 | 5 | +1.4 | -0.7 |
| green leg IV >= 1.2 x RV | 21 | +12.5 | -0.2 | 5 | +1.4 | -0.7 |
| green leg IV >= 1.5 x RV | 18 | +10.7 | -0.9 | 5 | +1.4 | -0.7 |

Neither beats the rule. The IV gate removes winners: high-IV calls are the ones that pay.

**Skip sales once the trade is up >= X%: full check** (`swing_cc_skip10.py`). Per-trade change vs the trade without calls, pt. Helped/hurt = trades the calls improved or worsened (sum in brackets).

| Variant | IS sum | IS helped | IS hurt | IS worst | OOS sum | OOS helped | OOS hurt | ex-2020 sum | top-3 share |
|---|---|---|---|---|---|---|---|---|---|
| rule | +34.9 | 29 (+37.5) | 3 (-2.6) | -2.4 | +2.1 | 5 (+2.8) | 1 (-0.7) | +11.8 | 38% |
| skip up >= 6% | +23.8 | 14 | 1 (-0.0) | 0.0 | +0.8 | 2 | 0 | +4.2 | 55% |
| skip up >= 8% | +27.2 | 18 | 1 (-0.0) | 0.0 | +2.8 | 5 | 0 | +7.1 | 45% |
| **skip up >= 10%** | **+29.2** | **19** | **1 (-0.0)** | **0.0** | **+2.8** | **5** | **0** | **+8.1** | **42%** |
| skip up >= 12% | +30.6 | 20 | 1 (-0.0) | 0.0 | +2.1 | 5 | 1 (-0.7) | +8.5 | 42% |
| skip up >= 14% | +29.5 | 23 | 2 (-2.4) | -2.4 | +2.1 | 5 | 1 (-0.7) | +9.3 | 43% |
| skip 10% + RSI leg bid >= 0.4% | +28.3 | 16 | 1 (-0.0) | 0.0 | +2.4 | 3 | 0 | +7.1 | 44% |

Per year, sum in pt:

| Year | rule | skip 6% | skip 8% | skip 10% | skip 12% | skip 14% |
|---|---|---|---|---|---|---|
| 2020 | 25.2 | 20.4 | 23.0 | 23.9 | 24.2 | 22.4 |
| 2021 | 2.0 | 0.0 | 0.4 | 1.5 | 1.5 | 1.5 |
| 2022 | 6.6 | 3.1 | 3.4 | 3.4 | 4.6 | 5.1 |
| 2023 | 1.2 | 0.4 | 0.4 | 0.4 | 0.4 | 0.7 |
| 2024 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 2025 | 1.2 | 0.8 | 1.9 | 1.9 | 1.2 | 1.2 |
| 2026 | 0.9 | 0.0 | 0.9 | 0.9 | 0.9 | 0.9 |

Verdict:
- **Skip-when-up works as a safety rule:** from 8% to 12%, no trade is ever made worse by a call, in-sample or out-of-sample. 10% is in the middle of that plateau, so it is not a lucky threshold.
- **The cost is real:** -5.7 pt in-sample, and -3.7 pt (+11.8 to +8.1) once 2020 is excluded. The cost falls on 2021-2022, where trades that rose 10%+ still let calls expire worthless.
- **The OOS gain (+2.8 vs +2.1) is one call worth 0.7 pt.** Do not read it as an edge.
- **2020 makes 72% of the rule's profit (25.2 of 34.9).** Outside 2020 the overlay is worth about +12 pt over 7 years, about 1-2 pt per year.
- **Choose by preference:** the rule for the most premium, skip-at-10% if a call must never cost a trade money.

## Covered calls: longer expiries, 3 and 5 sessions (2026-12-22)

`swing_cc_dte.py`, same 0.20 delta and triggers, latest expiry within 3 or 5 sessions (5 = a weekly), one call at a time until its expiry, buyback settlement. Missing chains fetched from ThetaData. Sum of trade-return changes, pt:

| Expiry | Bid floor | Skip up >= 10% | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|---|---|
| rule, 1-2 sessions | 0.8% | no | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| 3 sessions | 0.8% | no / yes | 71 / 51 | +9.4 / +5.8 | -14.9 | 8 / 7 | -4.6 / -3.8 | -7.0 |
| 3 sessions | 1.2% | no / yes | 31 / 15 | -0.1 / -7.0 | -16.9 | 5 / 4 | +0.6 / +1.3 | -0.7 / 0.0 |
| 3 sessions | 1.6% | no / yes | 27 / 13 | -5.7 / -9.7 | -16.6 | 5 / 4 | +0.6 / +1.3 | -0.7 / 0.0 |
| 5 sessions | 0.8% | no / yes | 119 / 94 | -171.6 / -169.5 | -19.4 | 34 / 31 | -39.5 / -39.3 | -10.0 / -11.6 |

(5 sessions at 1.2% / 1.6% not run: the job hit its timeout.) Longer expiries give a strong move more time to cross the 0.20-delta strike. The 2-green burst pauses for a day or two, not a week. Refuted: keep 1-2 DTE.

## Covered calls: 2 or 3 green 4h bars as the only trigger (2026-12-22)

`swing_cc_h4.py`: 0.20-delta 1-2 DTE call sold at the next 1h bar close after 2 or 3 green 4h bars, the 1h triggers off, buyback settlement. Missing chains fetched. Sum of trade-return changes, pt (no skip / skip sales once the trade is up >= 10%):

| Trigger | Bid floor | IS calls | IS sum | IS worst change | OOS calls | OOS sum | OOS worst change |
|---|---|---|---|---|---|---|---|
| rule (1h 2 green or RSI > 78) | 0.8% | 46 | +34.9 | -2.4 | 6 | +2.1 | -0.7 |
| h4 2 green | none | 200 / 153 | -36.6 / -43.8 | -11.8 | 96 / 78 | -5.7 / +2.5 | -5.8 |
| h4 2 green | 0.5% | 73 / 58 | -13.0 / -11.9 | -9.8 | 19 / 16 | -5.8 / -6.0 | -4.8 |
| h4 2 green | 0.8% | 16 / 13 | -3.3 / -7.2 | -9.1 | 0 | 0 | 0 |
| h4 3 green | none | 86 / 74 | -20.6 / -24.5 | -7.9 | 68 / 51 | -17.6 / -10.5 | -7.6 |
| h4 3 green | 0.5% | 28 / 26 | -5.3 / -2.9 | -5.2 | 12 / 9 | -6.2 / -6.4 | -4.8 |
| h4 3 green | 0.8% | 11 / 9 | -6.6 / -9.4 | -9.1 | 0 | 0 | 0 |

Every 4h variant loses money IS, and all but one lose OOS. A run of green 4h bars spans one or two days of rally, and that momentum tends to continue into the next 1-2 days. Two green 1h bars is a short burst that pauses. Refuted: the trigger has to be 1h.

## Covered calls: early buyback, then sell again on the next signal (2026-12-22)

`swing_cc_resell.py`: the rule's signals in time order. A call is open until bought back early (stock up >= X from the sale spot while the ask is below the sale bid, 5m quotes) or until expiry / the trade's exit day. The next signal after that sells a new call. The hold row reproduces the rule (+34.9 / +2.1), which checks the scheduling.

| Variant | IS calls | IS sum | OOS calls | OOS sum | Worst change IS / OOS |
|---|---|---|---|---|---|
| hold (rule) | 46 | +34.9 | 6 | +2.1 | -2.4 / -0.7 |
| buy back at stock +1%, re-sell | 48 | +25.1 | 6 | +1.0 | -2.4 / -0.7 |
| +2% | 47 | +26.8 | 6 | +1.1 | -2.4 / -0.7 |
| +3% | 46 | +28.1 | 6 | +1.2 | -2.4 / -0.7 |
| +4% | 46 | +30.9 | 6 | +0.9 | -2.4 / -0.7 |

Re-selling adds only 0-2 calls: after a buyback, a new signal with a bid >= 0.8% rarely comes before the old call would have expired. The buyback cost stays. Refuted.

## Covered calls: strike by moneyness instead of delta, and 2-green plus one more 1h condition (2026-12-22)

**2 green 1h bars plus one condition** (`swing_cc_better6.py`, RSI > 78 leg kept, bid >= 0.8%). Rule IS +34.9 / OOS +2.1. All 11 lose IS:

| Extra condition | IS | OOS |
|---|---|---|
| day >= +2% / >= +4% / < +2% | +27.4 / +14.2 / +18.0 | +0.2 / +0.2 / +2.1 |
| 1h RSI > 60 / < 60 | +22.0 / +18.0 | +0.2 / +2.1 |
| EMA20 ext > 1 / > 2 ATR | +22.3 / +10.8 | +1.4 / +0.2 |
| after 13:00 / before 13:00 | +17.8 / +24.3 | +0.2 / +2.1 |
| trade up > 0 / < 0 | +23.7 / +12.4 | +1.4 / +1.0 |

**Strike nearest spot x (1 + m) instead of the 0.20-delta strike** (`swing_cc_better6.py`, `swing_cc_otm.py`, rule triggers, buyback settlement). Per-trade change, pt. Helped/hurt = trades the calls improved or worsened (sum in brackets). Top-3 = sum of the 3 biggest gains.

| Variant | IS sum | IS helped | IS hurt | IS worst | OOS sum | OOS hurt | OOS worst | ex-2020 | top-3 |
|---|---|---|---|---|---|---|---|---|---|
| rule (0.20 delta, 0.8%) | +34.9 | 29 (+37.5) | 3 (-2.6) | -2.4 | +2.1 | 1 (-0.7) | -0.7 | +11.8 | +14.0 |
| +3% OTM, 0.8% | +19.2 | | | -14.9 | -16.5 | | -6.9 | | |
| +4% OTM, 0.8% | +46.2 | | | -13.0 | +0.4 | | -2.8 | | |
| +5% OTM, 0.8% | +44.0 | 42 (+73.6) | 8 (-29.6) | -13.5 | +1.3 | 3 (-1.9) | -1.3 | +10.2 | +19.8 |
| **+6% OTM, 0.8%** | **+44.3** | 41 (+61.5) | 3 (-17.2) | **-13.5** | **+2.4** | 1 (-0.3) | -0.3 | **+13.1** | +17.2 |
| +6% OTM, 0.5% | +33.3 | 47 (+61.2) | 7 (-27.9) | -13.5 | +2.9 | 2 (-0.5) | -0.3 | +12.2 | +14.5 |
| +6% OTM, 0.8%, skip up >= 10% | +37.8 | 31 (+51.2) | 1 (-13.5) | -13.5 | +2.4 | 1 (-0.3) | -0.3 | +7.4 | +17.2 |
| +7% OTM, 0.8% | +28.5 | 32 (+44.0) | 2 (-15.6) | -13.9 | +2.6 | 0 | 0.0 | +12.9 | +16.0 |
| +7% OTM, 0.5% | +19.6 | 42 (+48.8) | 7 (-29.2) | -13.9 | +5.0 | 0 | 0.0 | +16.4 | +13.3 |
| +8% OTM, 0.8% | +26.9 | 31 (+38.6) | 1 (-11.7) | -11.7 | +2.4 | 0 | 0.0 | +11.7 | +15.5 |

Per year, IS+OOS sum, pt (2020 / 2021 / 2022 / 2023 / 2024 / 2025 / 2026): rule 25.2 / 2.0 / 6.6 / 1.2 / 0.0 / 1.2 / 0.9; +6% OTM 0.8% 33.6 / 1.6 / 8.5 / 0.6 / 0.0 / 1.8 / 0.6.

- **+6% OTM, bid >= 0.8% is the first variant to beat the rule on IS, OOS and ex-2020** (+44.3 / +2.4 / +13.1 vs +34.9 / +2.1 / +11.8). +5% and +6% form a plateau (+44.0 / +44.3 IS), so it is not one lucky strike.
- **It pays for that with one bad tail:** 3 IS trades hurt for -17.2 pt, one by -13.5, vs the rule's worst of -2.4. The skip-up-10% filter does not remove it (it is a call sold early in the trade).
- **The gain over the rule is mostly 2020:** +8.4 of the +9.4 IS extra. Outside 2020 it is +1.3 pt over about 100 trades.
- Why: in high-IV names the 0.20-delta strike sits far above +6%. A fixed +6% strike is closer, so it collects more premium and accepts more risk. In low-IV names the +6% call's bid is under 0.8%, so no call is sold.
- Verdict: more premium, not a free improvement. Pick the +6% strike if one -13.5 pt hit to a trade is acceptable. Keep the 0.20 delta if no call should hurt a trade by more than about 2 pt.

## Covered calls: hybrid strike, the higher of the 0.20-delta strike and spot +m% (2026-12-22)

`swing_cc_hybrid.py` (flag `HYB` in `swing_cc_intraday.py`), rule triggers, buyback settlement. Per-trade change, pt. Hurt = trades the calls worsened (sum).

| Variant | IS sum | IS hurt | IS worst | OOS sum | OOS hurt | ex-2020 | top-3 |
|---|---|---|---|---|---|---|---|
| rule (0.20 delta, 0.8%) | +34.9 | 3 (-2.6) | -2.4 | +2.1 | 1 (-0.7) | +11.8 | +14.0 |
| +6% OTM, 0.8% | +44.3 | 3 (-17.2) | -13.5 | +2.4 | 1 (-0.3) | +13.1 | +17.2 |
| max(0.20 delta, +4%), 0.8% | +34.1 | 2 (-2.4) | -2.4 | +2.9 | 0 | +11.8 | +14.0 |
| **max(0.20 delta, +5%), 0.8%** | **+35.5** | **1 (-1.5)** | **-1.5** | **+2.8** | **0** | +11.5 | +14.0 |
| max(0.20 delta, +6%), 0.8% | +35.1 | 1 (-1.5) | -1.5 | +2.5 | 0 | +10.9 | +14.0 |
| max(0.20 delta, +7%), 0.8% | +34.9 | 1 (-1.5) | -1.5 | +2.4 | 0 | +10.7 | +14.0 |
| max(0.20 delta, +4..7%), 0.5% | -5.2..+13.7 | 7-17 | -11.4 | +0.2..+4.7 | 0-3 | -6.0..+14.2 | |

- The -13.5 trade of +6% OTM is FDX 2020-03-17 (strike +6% was below the 0.20-delta strike in the Covid crash, the stock then ran through it). The hybrid removes it.
- Hybrid +5%, 0.8%: IS +0.6, OOS +0.7, worst trade -1.5 instead of -2.4, no OOS trade hurt. ex-2020 -0.3. Same top-3. A small but clean improvement on tails, not a profit jump: the +9.4 IS extra of pure +6% OTM came from taking the FDX-type risk.
- Bid floor 0.5% loses with any hybrid (more sales at the lower strike floor in 2020).
