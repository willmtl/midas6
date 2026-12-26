# Reverse-engineering wallet 0x9efda3d6 (2026-12-26)

Script: `polymm/copycat.py 0x9efda3d6354152901fc4706c3b1a9ce50b45ad00 polymm/data/2026-12-25.jsonl.gz`. Fills from the public trades API, lined up with our recording. Edge and markout in Up-token terms, in his favour; "*" = classified from the book because no recorded print matched.



Assets: {'btc-5m': 12701, 'btc-15m': 2913, 'eth-5m': 77, 'eth-15m': 71}

## Maker or taker (* = from the book, no matching print)

| kind | fills | shares | median edge vs our fv | median spread | median 30 s markout | $ at 30 s |
|---|---|---|---|---|---|---|
| ? | 37 | 5086 | +0.1063 | 0.000 | +0.1150 | $+262 |
| inside* | 129 | 8305 | +0.0006 | 0.010 | -0.0022 | $-142 |
| maker | 3372 | 90428 | +0.0038 | 0.010 | +0.0050 | $+452 |
| maker* | 2334 | 151045 | +0.0394 | 0.010 | +0.0450 | $+11534 |
| taker | 8512 | 211056 | +0.0061 | 0.010 | +0.0050 | $+1608 |
| taker* | 1378 | 78888 | -0.0317 | 0.010 | -0.0450 | $-4008 |

## By seconds before the end

| tau <= | fills | shares | median edge vs our fv | median spread | median 30 s markout | $ at 30 s |
|---|---|---|---|---|---|---|
| 120 | 3772 | 109365 | +0.0079 | 0.010 | +0.0050 | $-286 |
| 30 | 142 | 4381 | +0.0287 | 0.010 | +0.0000 | $+0 |
| 300 | 8998 | 310269 | +0.0067 | 0.010 | +0.0075 | $+6919 |
| 60 | 1094 | 31489 | +0.0033 | 0.010 | +0.0050 | $-41 |
| 600 | 753 | 27935 | +0.0080 | 0.010 | +0.0050 | $+724 |
| 900 | 1003 | 61368 | +0.0103 | 0.010 | +0.0089 | $+2389 |

## By our fair value at the fill

| fv | fills | shares | median edge vs our fv | median spread | median 30 s markout | $ at 30 s |
|---|---|---|---|---|---|---|
| 0.0 | 507 | 16489 | +0.0076 | 0.010 | +0.0105 | $+129 |
| 0.1 | 1466 | 43891 | +0.0039 | 0.010 | +0.0095 | $+651 |
| 0.2 | 1546 | 45061 | +0.0070 | 0.010 | +0.0002 | $+244 |
| 0.3 | 1535 | 42902 | +0.0116 | 0.010 | +0.0050 | $+400 |
| 0.4 | 1658 | 63805 | +0.0068 | 0.010 | +0.0050 | $+1202 |
| 0.5 | 1860 | 65726 | +0.0087 | 0.010 | +0.0150 | $+1239 |
| 0.6 | 1645 | 69528 | +0.0105 | 0.010 | +0.0150 | $+2186 |
| 0.7 | 1639 | 55319 | +0.0067 | 0.010 | +0.0050 | $+748 |
| 0.8 | 1615 | 51650 | +0.0077 | 0.010 | +0.0081 | $+1232 |
| 0.9 | 1753 | 58437 | +0.0045 | 0.010 | +0.0050 | $+776 |
| 1.0 | 538 | 31999 | +0.0080 | 0.010 | +0.0130 | $+899 |

## Windows (405 resolved)

- PnL (trades only, no fees): total $+11,491, median $+7.20, positive 277/405
- net position at the end on the winning side in 186/357 windows; flat in 48
- median shares traded per window 885, median |net| at the end 17

## Findings
- Market: almost only BTC 5m (12,701 of 15,762 fills), some BTC 15m, hardly any ETH. About 44 fills and 885 shares per window, 20-share clips.
- He makes and takes. Matched prints: 8,512 taker fills (211k shares) and 3,372 maker fills (90k shares). Both have a small positive edge against our fair value (+0.4 to +0.6c) and a positive 30 s markout (+0.5c): he is not picked off, unlike our simulated maker (-1.5c).
- Taker edge +0.6c is below the 1.25c fee at p=0.5 (fee = 0.05 p(1-p)), so his taker fills only pay if his fair value is better than ours, or he has a fee rebate tier.
- Stays flat: median net position at the end 17 shares out of 885 traded; on the winning side in 186 of 357 windows (coin flip). He earns the spread and short-term edge, not direction.
- PnL from trades, no fees: +$11,491 on 405 windows, median +$7.20, positive in 277.
- The biggest dollar line (book-classified maker fills, +3.9c edge, +$11.5k at 30 s) has no matching print, so its classification is uncertain.
- Copying his fills live is not possible (the market feed carries no wallet; the trades API lags). Copy the style: BTC 5m, 20-share clips, tight inventory, quote and take at about 1 tick of edge.
