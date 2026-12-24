# Stock buys replaced by at-the-money 45-day calls (2026-12-24)

Question (user): whenever the mix buys shares (IBIT etc.), buy an at-the-money call with ~45 days to expiration instead.

Script `engine/experiments/swing_wheel/atm_call_swap.py`. Same entry and exit days as the share trades; call = expiration
nearest 45 DTE (30-60), strike nearest spot, bought at the ask, sold at the bid (also shown at mid). Quotes: 15:50 chains
where cached (`chain_1550`), 16:15 EOD chains otherwise (`chain_eod`); trades on names with no chain are dropped. Returns
are per trade as % of the share notional; "1 call/100sh" = same share count (about half the delta, premium only at risk),
"2 calls/100sh" = about the same delta. shortcut: the cash freed by the calls (90%+) earns nothing here; at 4.5% bills that
adds about +0.3% per 28-day swing trade, not enough to change any verdict.

Stock-buying parts of the mix covered: 4%-day pullback swing sleeve (single stocks), RSI(2) dip-buy (15 ETFs), open-interest
reset BTC sleeve on IBIT (the 14 real-quote episodes of `btc_oi_reset_sleeve_deep.md`). Wheel assignments are not stock buys
by choice and stay as they are.

## Result (sum of per-trade %, without the top 5 trades, worst 5, win rate)

| sleeve | form | all | IS 2020-23 | OOS 2024+ |
|---|---|---|---|---|
| 4% pullback swing (101 trades, median premium 7.6%, hold 28 days) | shares | +1017 / ex5 +888 / worst5 -75 / 84% | +725 | +291 / ex5 +184 / worst5 -25 |
| | 1 call, ask-bid | +345 / +266 / -50 / 63% | +204 | +142 / +78 / -22 |
| | 2 calls, ask-bid | +691 / +531 / -100 / 63% | +408 | +283 / +156 / -43 |
| RSI(2) ETFs (565 trades, premium 3.1%, hold 5 days) | shares | +336 / +313 / -38 / 73% | +164 | +171 |
| | 1 call, ask-bid | -546 / -556 / -55 / 35% | -277 | -270 |
| | 1 call, mid | +40 / +24 / -25 / 61% | +7 | +33 |
| IBIT OI-reset (14 episodes, premium 6.4%, hold 20 days, all OOS) | shares | +47.6 / ex5 -23.8 / worst5 -41.0 / 64% | | |
| | 1 call, ask-bid | +24.5 / -20.5 / -22.0 / 57% | | |
| | 2 calls, ask-bid | +49.0 / -41.0 / -44.0 / 57% | | |

- Swing sleeve: one call keeps 0.39 of the up-trade gains but takes 0.78 of the down-trade losses (bid/ask 0.84% of notional
  per round trip on single-stock options, plus time decay). Two calls trail shares in IS and match them OOS with a worse worst-5.
- RSI(2): 5-day holds can't pay the option spread (0.41% of notional) and decay out of a ~0.6% average move; calls lose even on
  the up trades (capture -0.44). Even at mid they keep only 12% of the share sum.
- IBIT: one call halves both gains and losses (capture 0.52 up / 0.54 down), so it is a smaller position, not a better one;
  two calls = shares with a slightly worse tail.

**Verdict: refuted, keep buying shares.** In no sleeve does the call beat the shares at equal delta, in IS or OOS, and the
calls never improve the tail at equal delta. The only thing the calls do is cap the loss per trade at the premium, which you
get just as well by buying fewer shares. Caveats: 101/162 swing trades had chains (EOD quotes for 83 of them, wider than 15:50);
RSI(2) entry uses the 15:50 quote on the signal day, whose close sets the signal.
