# Calls only when options are cheap (2026-12-26)

Script: `engine/experiments/swing_wheel/iv_cheap_calls.py`, output `iv_cheap_calls.txt`. Same call engine as `call_leverage.py`
(delta-picked 30-60 DTE calls, ask in / bid out, premium is the capital, freed capital to the stack). Each shares-leg trade and each
IBIT episode of the BTC legs is decided at entry: calls if cheap, shares otherwise. Rules fixed before the run: 30d ATM IV / 20d
realized vol < 1, IV rank < 30% (prior 252 sessions), both.

Baseline = main mix with BTC legs as IBIT shares from Nov 2024 (same period as the calls): 69.1% CAGR / Sharpe 3.03 / DD -12.5%,
OOS 59.0 / 2.95.

| rule | fires (shares leg / IBIT episodes) | shares-leg trades on calls, ex top 5 (IS / OOS) | BTC legs 2024+ | mix, same weights |
|---|---|---|---|---|
| IV/RV < 1, delta 0.50 | 79 of 103 / 3 of 15 | calls +86% vs shares +213% / -13.0% vs +1.6% | sleeve +10.9% vs +13.0% | 69.4 / 2.82, ex best 10 days 2.54 |
| IV/RV < 1, delta 0.70 | 79 / 3 | +152% vs +216% / -13.5% vs +1.6% | | 69.6 / 2.83 |
| IV rank < 30%, delta 0.50 | 2 / 9 | tie (2 trades) | sleeve +6.3% vs +13.0% | 69.3 / 3.01 |
| both | 2 / 2 | tie | sleeve +11.7% vs +13.0% | 69.1 / 3.03 (tie) |

Delta 0.85 gives the same picture.

Verdict: refuted. IV/RV < 1 is not a "cheap" signal for our entries: it fires on most trades, and the calls lose the tails in
both IS and OOS. IV rank < 30% almost never fires on the swing entry (it buys pullbacks, when IV is up). On IBIT it fires on 9 of
15 episodes and halves the return (calls lose to the spread and theta in the quiet periods). The combined rule is too rare to matter.
Refitting the weights does not recover Sharpe or CAGR. Calls stay out of every technique.
