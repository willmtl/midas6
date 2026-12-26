# Market-wide borrow stress as an IWM / QQQ timing signal: LEAD (2026-12-25)

Scripts: `engine/experiments/market_borrow_stress{,2,3}.py`; outputs `market_borrow_stress{,2,3}.txt`, daily series `market_borrow_stress_rows.csv`.

## Signal
- Daily liquid universe (close >= $5, 20-session dollar volume >= $5M, previous session); IBorrowDesk fee (daily max over conids).
- Hard-to-borrow share = fraction of the universe with IBKR fee >= 5%; z-score vs its past 252 sessions (shifted, no look-ahead).
- Cut fixed on IS (<= 2023): z above its IS 80th percentile (1.46).

## Results
- Quintiles, next 20 sessions: top quintile IWM +2.84% IS / +3.64% OOS, QQQ +3.2 / +4.5; other quintiles 0.4-1.5%. Rank corr +0.165 IS / +0.181 OOS. Median fee and availability-change series: weaker, mixed.
- Non-overlapping episodes alone: n 27, IWM median +1.50% vs all days +1.02%. Weak on its own.
- **Dip + borrow stress** (ETF past 20-session return below its IS 33rd percentile AND z above the cut), buy next open, hold 20 sessions, 2 bp a side, no overlap:

| | n | median | win | ex-best | worst | IS | OOS |
|---|---|---|---|---|---|---|---|
| IWM dip + stress | 13 | +4.90 | 69% | +4.14 | -10.5 | +3.39 (11) | +9.52 (2) |
| IWM dip alone | 58 | +0.58 | 59% | +0.56 | -27.4 | +0.20 | +0.90 |
| IWM stress alone | 27 | +1.46 | 59% | +1.26 | -14.2 | +1.46 | +2.17 |
| IWM buy-and-hold blocks | 113 | +0.66 | 56% | +0.48 | -25.1 | +0.52 | +0.85 |
| QQQ dip + stress | 14 | +5.53 | 79% | +4.76 | -11.8 | +4.76 (11) | +8.60 (3) |
| QQQ dip alone | 61 | +1.98 | 67% | +1.46 | -23.7 | +3.23 | +0.97 |
| QQQ stress alone | 27 | +4.42 | 67% | +3.51 | -16.0 | +2.56 | +5.18 |

- IWM trades: 2018-02 +6.7, 2020-03 +1.1, 2020-06 +7.6, 2020-09 +3.4, 2021-03 -2.2, 2022-03 -0.2, 2022-04 -10.5, 2022-05 -4.8, 2022-06 +4.9, 2022-09 +8.0, 2022-12 +7.4, 2025-04 +10.6, 2026-03 +8.4. Ex-2020 median +5.8. Spread over 6 years, not a 2020 artifact.
- Same ordering at 10 and 40 sessions (IWM 40: +7.47 vs dip alone +3.89; worst -13.7 vs -33.8).
- Wheel risk: in the top stress quintile QQQ's worst close over the next 5 sessions is worse (10th pct -4.85% vs -3.55% in the bottom quintile; 23% vs 15% below -3%). Stress = short-term drawdown risk, then a rebound.

## Use
- A market-timing trigger: after a dip, high market-wide borrow stress (shorts crowding in) marks a capitulation low; add IWM / QQQ exposure (or sell 20-40 session puts sized up) for 20 sessions. Avoid adding weekly short puts during the first 5 sessions.
- Caveats: n 13-14 trades in 9 years, OOS only 2-3; signal fires ~1.5 times a year. Paper-trade; recompute monthly from the IBorrowDesk refresh.

## Robustness and stack check (2026-12-25; `market_borrow_stress4.py`, `market_borrow_stress5.py`)
- Universe: every US stock in the grouped daily bars with an IBorrowDesk row, close >= $5, 20-session dollar volume >= $5M (about 2,600 names a day).
- Cut grid (stress 70/80/90th pct x dip 25/33/50th pct x hold 10/20/40): stress >= 80th beats dip alone in 16 of 18 IWM / QQQ cells; 70th is mixed. Stronger as the cut tightens (IWM 90th / 40 sessions +11.2%, n 7).
- 15 ETFs, hold 20: dip + stress beats dip alone in all 15 (e.g. SPY +4.55 vs +1.72, MDY +5.20 vs +1.77, XBI +4.23 vs +0.64; weakest XLV +1.37 vs +0.40). Same dates in every ETF, so this is ~13 market episodes, not 200 trades.
- VIX control: corr(stress z, VIX z) 0.25. Dip + VIX high, stress not high: IWM +0.88 (n 23), same as dip alone. Dip + stress, VIX not high: IWM +5.40 (n 8). Not a VIX proxy.
- Placebo (stress series circularly shifted, 500 draws): IWM real +4.90 vs placebo 95th pct +2.94 (0.0% of draws beat it); QQQ +5.53 vs +4.05 (0.8%).
- **Wheel stack overlay (wheel_final_equity, 2020-03+):** the wheel already earns more after signals (20-session median +2.39% vs +1.37% all windows). Adding IWM on signal: 0.25x CAGR 31.3 -> 32.8% but Sharpe 1.83 -> 1.74, max drawdown -9.6 -> -12.0%; 1.0x Sharpe 1.40, max drawdown -25.2%. 2022 signals lost (-4.7% at 0.5x). 2024+ only: 0.5x IWM Sharpe 1.73 -> 1.82, same drawdown (3 trades). QQQ overlay worse.

## Verdict
Real signal (placebo, all ETFs, independent of VIX), but NOT worth adding to the live wheel as leveraged extra exposure: it lowers Sharpe and deepens drawdown because the wheel is already long into these windows. Possible uses: deploy idle cash only (no leverage), or as a "don't cut exposure after a drop" rule. Paper-track signals; revisit if a 2024+ sample of 8+ trades holds.

## Subsets vs whole universe (`market_borrow_stress6.py`, 2026-12-25)
Hold 20, dip + stress, placebo = share of 300 circular shifts >= real median.

| series | IWM med (n) / placebo | QQQ | SPY |
|---|---|---|---|
| all, fee >= 5% (current) | +4.90 (13) / 0.0% | +5.53 (14) / 0.3% | +4.55 (15) / 0.0% |
| top 500 by dollar volume | +1.55 (19) / 25% | +3.71 (20) / 7.7% | +4.11 (25) / 0.3% |
| dollar-volume rank 501-1500 | +5.14 (15) / 0.7% | +1.82 (14) / 49% | +4.20 (17) / 0.0% |
| dollar-volume rank 1501+ | +3.47 (14) / 6.0% | +4.76 (15) / 2.0% | +4.21 (16) / 0.3% |
| price $5-20 | +4.60 (16) / 0.3% | +4.28 (14) / 2.0% | +3.49 (17) / 4.7% |
| price $20+ | +5.60 (14) / 0.0% | +6.44 (15) / 0.0% | +4.74 (16) / 0.0% |
| all, fee >= 1% | +1.06 (21) / 37% | — | +2.19 (24) / 29% |
| all, fee >= 20% | +2.39 (19) / 11% | — | +2.37 (23) / 25% |

No subset is clearly better. Price $20+ is a hair better on all three ETFs but within noise and picked after the fact; every size bucket alone is weaker or inconsistent (top 500 fails on IWM, mid fails on QQQ). The 5% fee cut beats 1% and 20%. Keep the whole universe: breadth is the signal.

## Market-cap weighting (2026-12-26, `engine/experiments/market_borrow_stress_mcap.py`)

User idea: weight each name by market cap instead of counting names equally. Market cap = SEC dei
EntityCommonStockSharesOutstanding (usable 10 days after its date) x previous raw close, 50M-5T band; 5,990 of 10,699
universe tickers have SEC shares. Weighted hard-to-borrow share = sum(w * [fee >= 5%]) / sum(w). Same dip + stress rule,
300-draw placebo. Output: `market_borrow_stress_mcap.txt`, rows `market_borrow_stress_mcap_rows.csv`.

Weighted share medians: equal weight 8.7%, sqrt market cap 1.5%, dollar volume 2.0%, market cap 0.9%.
Hard-to-borrow names are small, so cap weighting leaves a near-empty, noisy series.

| weight | IWM med (n) / placebo | QQQ | SPY |
|---|---|---|---|
| equal weight (current) | +4.90 (13) / 0.0% | +5.53 (14) / 0.3% | +4.55 (15) / 0.0% |
| sqrt market cap | +3.67 (19) / 1.7% | +3.97 (21) / 3.7% | +2.45 (22) / 24% |
| market cap | +3.02 (26) / 3.3% | +3.04 (25) / 19% | +2.85 (27) / 13% |
| dollar volume | +1.07 (23) / 43% | +1.37 (23) / 70% | +2.19 (26) / 32% |

Dip alone: IWM +0.58, QQQ +1.98, SPY +1.72. Every weighting is positive, but equal weight is best on all three ETFs
and is the only one that passes placebo everywhere. Verdict: keep equal weight. (The script's "corr with equal weight"
and "coverage" lines are mislabeled, so ignore them; the trade results are unaffected.)
