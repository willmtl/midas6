# BTC legs on top of the 58.1% long-only mix

2026-12-25 (user: "you should have some btc technique in there"). Script `engine/experiments/onchain_btc/btc_mix58.py`, raw
`btc_mix58.txt`. The saved BTC sleeve (user decision 2026-12-23, techniques.md: 20d trend AND NUPL > its 180d SMA AND +DI(14) >
-DI(14) AND crowd filter, x1.5 when price < 1.2 x its 155d average, only while QQQ > 200d) and the capitulation DCA (buy 1/52 each
Monday while NUPL < 0, sell all at NUPL > 0.6) were never added to the 58.1% mix. BTC calendar-day returns compounded onto US
sessions, prior-day signals, 10 bp per change, financing 0.5% a year on the weight. Data: `engine/.cache/onchain_btc` (shared).

| row | full CAGR / Sharpe / DD | IS (2020-23) | OOS (2024+) CAGR / Sharpe / DD | Sharpe without the BTC leg's best 10 days |
|---|---|---|---|---|
| 58.1% mix (live) | 58.1 / 2.98 / -11.3 | 62.4 / 3.20 | 52.7 / 2.72 / -9.3 | 2.75 (mix's own best 10) |
| + saved sleeve gated 10% | 67.5 / 3.26 / -11.8 | 75.2 / 3.56 | 58.1 / 2.87 / -9.3 | 3.12 |
| + saved sleeve gated 20% | 77.4 / 3.36 / -12.2 | 88.8 / 3.68 | 63.6 / 2.94 / -9.4 | 3.17 |
| + saved sleeve gated 30% | 87.5 / 3.34 / -12.7 | 103.0 / 3.64 | 69.2 / 2.94 / -9.5 | 3.13 |
| + capitulation DCA 20% | 61.2 / 3.07 / -10.9 | 66.4 / 3.30 | 54.7 / 2.79 / -9.4 | 2.99 |
| **+ saved gated 20% + capitulation 20%** | **80.8 / 3.40 / -12.0** | **93.3 / 3.71** | **65.8 / 2.99 / -9.4** | **3.21** |
| same, 30 bp per change | 79.1 / 3.35 / -12.1 | 91.7 / 3.66 | 64.1 / 2.93 / -9.4 | 3.15 |
| same, +1 day lag and 30 bp (IBIT in US hours) | 74.9 / 3.20 / -11.4 | 86.8 / 3.47 | 60.7 / 2.84 / -11.4 | 3.01 |

- Correlation with the mix 0.02 for every BTC leg. Saved sleeve alone Sharpe IS 1.85 / OOS 1.31; capitulation DCA 1.00 / 1.09.
- By year, saved 20% + capitulation 20% vs live: 2020 +205 vs +111, 2021 +38 vs +19, 2022 +90 vs +92, 2023 +88 vs +50, 2024 +34 vs +8,
  2025 +88 vs +90, 2026 +81 vs +74. Better in 5 of 7 years, flat in 2022 (sleeve out in the bear) and 2025.
- Ex-2020: 51.7% / 2.93 -> 67.9% / 3.24 (as tested), 62.5% / 3.05 (+1 day lag, 30 bp).
- QQQ gate vs no gate: nearly identical (no gate 78.9 / 3.40 at 20%); keep the gate as decided.

## Caveats
- The sleeve's rules were chosen on BTC history through 2026 (crowd filter from a search on 2022+ data), so 2024+ is not a clean
  out-of-sample for the BTC rules; the mix weights are. The +1 day lag / 30 bp row is the honest planning number.
- BTC sleeve DD standalone about -12% (2024+) to -34% (2018-21); a crypto crash while the sleeve is on hits overnight/weekend.
- Today: NUPL -0.00, saved sleeve off, QQQ gate off; capitulation DCA would hold 6% of its budget (buying since 2026-12-07).

## Verdict
Biggest improvement found for the full strategy: add saved BTC sleeve 20% (gated) + capitulation DCA 20%. Realistic: 74.9% CAGR /
3.20 Sharpe / -11.4% DD vs 58.1 / 2.98 / -11.3; 2024+ 60.7 / 2.84 vs 52.7 / 2.72. Not wired into the live advisor (needs user decision).
