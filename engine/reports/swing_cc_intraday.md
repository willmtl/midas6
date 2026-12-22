# 1-2 DTE 0.20-delta covered calls on the 4% day pullback10 trades, timed on 1h/4h bars (2026-12-22)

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
