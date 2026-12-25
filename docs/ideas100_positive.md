# Positive results from the 100-ideas batch (2026-12-25)

Ideas: `engine/reports/new_ideas_2026-12-25.md`. Harness: `engine/experiments/ideas100/` (h.py: stack gates / sleeves;
puts.py: weekly put cycles). Baseline: live stack 44.90 CAGR / 2.36 Sharpe / -10.98 max DD daily (weekly 48.12 / 2.48 /
-10.44). Positive = higher CAGR and higher Sharpe than the stack, in both IS (2020-23) and OOS (2024+), surviving
dropped top days. Raw tables: `engine/reports/ideas100_*.md`.

| # | idea | result (CAGR / Sharpe / max DD) | vs stack | IS / OOS Sharpe | notes |
|---|---|---|---|---|---|
| 6 | SMH 0.20-delta weekly put, 25% extra on margin, only while SMH > 200-day | 51.49 / 2.56 / -10.98 (weekly) | 48.12 / 2.48 | 2.55 / 2.56 vs 2.43 / 2.54 | all 4 gates tried beat the stack; same risk via 1.07x stack gives no Sharpe gain; needs margin |
| 8 | NDX / XND index puts instead of QQQ (60/40 tax) | after-tax 33.69 vs 28.51 | +5.2 CAGR after tax | same | tax measurement only; XND liquidity unchecked |
| 87 | BTC/ETH sleeve (stronger by 14d ETH/BTC ratio), 10% on margin, only while BTC > 50-day | 55.93 / 2.67 / -10.62 | +11.0 CAGR, +0.31 Sharpe | 2.96 / 2.33 (stack 2.53 / 2.17); drop top 10 days 2.39 | every MA (50/100/200) x lookback (14/30/60) cell beats the stack; trend filter does most of it (plain BTC > 50d: 52.43/2.58); spot crypto before 2024, IBIT/ETHA now; [report](../engine/reports/ideas100_61_100b.md) |

Near-misses (real effect, not enough at the stack level):
- 1 open-interest wall strike: put Sharpe 1.59 vs 1.42 in both halves, beats 99th placebo; stack splice flat (2.49 vs 2.48).
- 28 inverted, ITB while lumber PPI 3m change < 0 (25% on margin over the stack): 51.87/2.45 vs 44.90/2.36, IS 2.68 vs 2.53, OOS Sharpe ties (2.17), positive every year. `ideas100_21_36.md`.
- 84 eggs: CALM 25% on margin while BLS egg price 3m change > +20% (45-day lag): 48.31/2.45, IS 2.62, OOS 2.26, drop top 10 days 2.15; 6/6 episodes positive, best removed 2.40; n = 6, paper-trade first.
