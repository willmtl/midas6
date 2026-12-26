# Who wins on Polymarket BTC/ETH up/down (2026-12-26)

Script: `polymm/wallets.py 24 btc,eth`, public trades API (v2/trades by condition), PnL = trades held to resolution, fees not included. Shortcut: the API does not say whether a fill was maker or taker.

# Wallets on btc,eth up/down, last 24 h, 764 windows, 7644 wallets

| wallet | PnL | windows won/played | fills | median s before end | share of fills in last 60 s | median price | median size |
|---|---|---|---|---|---|---|---|
| 0x69d9756a | $+11,968 | 2/3 | 33 | 140 | 0% | 0.332 | 858 |
| 0x9efda3d6 | $+11,521 | 279/408 | 15820 | 173 | 8% | 0.480 | 20 |
| 0xac73d16c | $+8,826 | 2/3 | 63 | 145 | 5% | 0.429 | 824 |
| 0xca2218e1 | $+8,231 | 2/2 | 23 | 244 | 0% | 0.515 | 710 |
| 0x59fe5150 | $+7,000 | 4/8 | 144 | 294 | 1% | 0.480 | 211 |
| 0x6d2a5dec | $+6,183 | 398/692 | 24437 | 197 | 8% | 0.545 | 22 |
| 0x764fd57b | $+5,714 | 145/237 | 5946 | 118 | 26% | 0.600 | 23 |
| 0x0a4c657f | $+5,589 | 2/4 | 9 | 106 | 0% | 0.120 | 414 |
| 0x26e75420 | $+3,852 | 55/88 | 316 | 310 | 3% | 0.510 | 197 |
| 0x3802d508 | $+3,755 | 75/107 | 232 | 220 | 15% | 0.495 | 62 |
| 0xb0a3c4d6 | $+3,647 | 413/687 | 8009 | 236 | 9% | 0.410 | 10 |
| 0xc5e62509 | $+3,295 | 70/76 | 239 | 113 | 17% | 0.921 | 206 |
| 0x0db98a11 | $+3,201 | 405/682 | 7861 | 236 | 9% | 0.590 | 10 |
| 0xfb30ac0f | $+3,065 | 406/684 | 6190 | 263 | 7% | 0.510 | 40 |
| 0x672c9e06 | $+3,034 | 44/95 | 552 | 100 | 25% | 0.650 | 20 |
| ... |||||||
| 0x1fac7239 | $-6,474 | 35/54 | 89 | 239 | 3% | 0.760 | 105 |
| 0xb3dc5168 | $-6,725 | 7/18 | 72 | 606 | 1% | 0.395 | 1026 |
| 0x1bd38242 | $-7,042 | 22/48 | 282 | 276 | 1% | 0.510 | 887 |
| 0x7d211801 | $-11,117 | 1/3 | 41 | 182 | 29% | 0.600 | 495 |
| 0xcc65d662 | $-11,173 | 107/137 | 5876 | 143 | 7% | 0.830 | 52 |

All wallets: 3691 positive of 7644; total $-11,101 (trades only, fees not included); top 10 = $+72,640

## Findings
- Market-making bots win: 0x9efda3d6 (+$11.5k, 15,820 fills), 0x6d2a5dec (+$6.2k), 0xb0a3c4d6, 0x0db98a11, 0xfb30ac0f (+$3-4k each). Each trades about 400-690 of the 764 windows, 10-40 shares per fill, median price near 0.50, mostly 2-5 minutes before the end, under 10% of fills in the last 60 s. Each wins 58-68% of its windows.
- Late favourite buyer: 0xc5e62509, median price 0.92, won 70 of 76 windows, +$3.3k. The biggest loser does the same (0xcc65d662, median 0.83, won 107 of 137, -$11.2k): buying the favourite is pennies in front of a steamroller unless the fair value is very good.
- Big one-off bets (2-4 windows, 400-1,000 shares) are on both ends of the table: luck, ignore.
- So market making these markets does pay for someone, at about our size, in one day; our simulated maker loses. The gap is fair value and speed, not the strategy.

## Next
- Match the top bot's fills against our recorded book (maker or taker, how far from our fair value, how fast after a Binance move).
- Repeat over several days: one day of PnL is noise for the one-off bettors, less so for bots with thousands of fills.
