# RSI(2) dip as a short ATM put (`engine/experiments/swing_wheel/rsi2_puts.py`, outputs engine/.cache/rsi2_puts{,_mid}.txt)

8 live ETFs with cached chains (SPY QQQ IWM XLE XLF XLI XLP XLV), 2020+. On the live RSI(2) entry, sell the put nearest
spot, first expiry >= 7 DTE, at the bid; mark at mid; close at the ask on exit (close > SMA5) or intrinsic at expiry,
re-sold while the signal holds. Cash-secured, P&L / strike, 1/15 of capital per ETF. Control: shares on the same days.
EOD chain_eod quotes, not 15:50. Ex = excess over bills Sharpe all / IS / OOS; stack on this window 2.32 / 2.47 / 2.15.

| version | stream ex | %/yr | maxDD | stack + 1x ex | stack + 2x ex |
|---|---|---|---|---|---|
| puts, bid/ask fills | -0.75 / -0.75 / -0.77 | -1.21 | -8.94% | 2.22 / 2.35 / 2.06 | 2.09 / 2.21 / 1.95 |
| puts, mid fills (no cost) | 0.93 / 0.52 / 1.68 | 1.45 | -3.55% | 2.38 / 2.49 / 2.25 | 2.42 / 2.49 / 2.33 |
| shares, same days | 0.92 / 0.51 / 1.74 | 2.15 | -3.04% | 2.42 / 2.51 / 2.31 | 2.46 / 2.48 / 2.44 |

Tails: puts (bid/ask) worst month -3.55%, worst 3 -5.71%; shares worst month -2.46%, worst 3 -4.47%, best 3 months = 30% of total.
Verdict: REFUTED. Even cost-free, the put matches the shares' Sharpe at less return; with the spread it loses money.
No vol premium to harvest on top of the dip at a 1-2 week hold.
