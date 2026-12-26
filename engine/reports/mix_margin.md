# Best mix with margin allowed, without liquidation risk (2026-12-25)

User: "using options or using margin is fine, just not overlevered into potential liquidation risk". The script is
`engine/experiments/swing_wheel/mix_margin.py`; output is in `mix_margin.txt`. It uses the sleeves of `mix_unlevered.md`.

## Method
- Sum of weights is capped at 1 / 1.25 / 1.5 / 2. A sum of 2 is the Reg-T overnight limit.
- The part above 1 is a margin loan, charged at bills + 1%.
- Weights are picked on IS 2020-23. OOS 2024+ is read once.
- Liquidation check:
  - Gross = sum of weights. This is an upper bound: it assumes every sleeve is fully invested.
  - A margin call (25% maintenance) comes at a drop of the held book of (1 - .25g) / (.75g).
  - That is compared with the worst day and worst 5 days we actually had, and with a crash day. On the crash day, stocks, ETFs and options sleeves fall 20%, BTC falls 40%, and shorts move 20% against us.

## Results, long-only (full CAGR / Sharpe / DD; OOS CAGR / Sharpe)
| Mix | Full | OOS | ex-2020 | Gross | Margin call at a book drop of | Worst day | Weights |
|---|---|---|---|---|---|---|---|
| Live 58.1% mix | 58.1 / 2.98 / -11.3 | 52.7 / 2.72 | 51.7 / 2.93 | peak 2.34 (2020-04-06, intraday), p99 1.78 | 24% at the peak | | stack, shares leg 2%/trade (no cap), buyback day trade 10, noise long 40 |
| Gross <= 1, max CAGR with Sharpe >= 80% of max | 37.5 / 2.92 / -7.3 | 31.5 / 2.67 | 32.2 / 2.83 | 1.00 | none | -4.1% | stack 60, BTC sleeve 22, buyback day trade 10, noise long 6, bull call 2 |
| Gross <= 1.25, same rule | 47.9 / 2.91 / -9.2 | 40.1 / 2.67 | 41.1 / 2.81 | 1.24 | 74% | -5.1% | stack 74, BTC sleeve 28, buyback day trade 14, noise long 4, bull call 2, capitulation buying 2 |
[… 31 lines elided …]
"just not overlevered into potential liquidation risk"). Same sleeves, sum of weights capped 1 / 1.25 / 1.5 / 2, loan at bills + 1%.
Long-only gross <= 1.5 (max CAGR, IS Sharpe >= 80% of max): 62.5 / 2.91 / -11.7, OOS 53.4 / 2.66, ex-2020 53.8; stack 98, BTC sleeve
32, buyback 18, bull call 2; margin call only at a 56% book drop vs live mix peak gross 2.34 (call at 24%). Gross <= 2: 88.3 / 2.90 /
-15.2, OOS 74.7. With shorting gross <= 2: 54.3 / 3.44 / -7.4 (OOS 36.8). Lever-the-max-Sharpe mixes: Sharpe ~3.3 but low CAGR. Not wired live.
