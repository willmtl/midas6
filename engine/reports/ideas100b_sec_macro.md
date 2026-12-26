# New ideas 2026-12-26: 23 bottom-up Nasdaq-100 earnings growth, 68 fundamentally weighted Nasdaq-100 (2026-12-26)

Script: `engine/experiments/ideas100b/sec_macro.py` (raw output `engine/reports/ideas100b_sec_macro.txt`).
Nasdaq-100 proxy = top 100 market cap among names whose current SEC listing is Nasdaq (`company_tickers_exchange.parquet`).
Tracks QQQ: monthly corr 0.984, tracking error 3.4%/yr. Biases: survivorship (current ticker list only), names that switched
exchange, financials not removed, XBRL frames are restated values (45-day lag for quarters, 90 for fiscal years).

## 23 Bottom-up Nasdaq-100 earnings growth: REFUTED
Previously BLOCKED (`ideas100b_21_23_blocked.md`); unblocked by the SEC frames.
Signal = sum of members' latest-quarter net income vs the same quarter a year earlier (members with both), available 45 days
after quarter end; "rising" = growth higher than 3 months earlier -> hold QQQ next month, else cash.
- Rising on 52% of months. QQQ next month: IS rising +2.28% (med 2.86) vs not +0.81% (med 0.87);
  OOS 2024+ rising +1.17% (med 1.40) vs not +1.84% (med 1.03). The IS edge reverses OOS on the mean.
- QQQ when rising, else cash: 10.1% / 0.84 / -17.4% (IS 11.0% / 0.89, OOS 7.1% / 0.63), ex best 10 months 2.9%,
  vs QQQ hold 18.9% / 1.00 / -33.1% (ex best 10 months 7.2%).
- Variant 2, growth positive (74% of months): 12.4% / 0.82 / -30.2%; OOS always on (= QQQ).
- 2 variants. Not tested inside the main strategy because the standalone timing loses to buy-and-hold in OOS and the
  main strategy refit already gives a plain QQQ overlay 0 weight (`ideas100b_sec_mix.md`).

## 68 Fundamentally weighted Nasdaq-100: REFUTED on return (lower drawdown only)
Monthly reweight, 10 bp per side on turnover.
| weighting | full CAGR / Sharpe / DD | IS | OOS | ex best 10 months |
|---|---|---|---|---|
| market cap | 17.3% / 1.02 / -31.6% | 16.9% / 1.01 | 19.2% / 1.07 | 9.5% / 0.68 |
| TTM revenue | 16.1% / 1.09 / -24.2% | 14.6% / 0.99 | 22.9% / 1.58 | 9.2% / 0.75 |
| TTM operating cash flow | 17.2% / 1.06 / -25.9% | 17.4% / 1.07 | 16.2% / 1.00 | 9.7% / 0.72 |
- Revenue minus cap weight: -0.12%/mo t -0.9 (IS -0.19, OOS +0.20), ex best 10 months -0.38.
- Cash-flow minus cap weight: -0.02%/mo t -0.2 (IS +0.03, OOS -0.24), ex best 10 months -0.28.
- 2 variants. The drawdown is 6-7 points smaller, but the return is not higher and the sign flips between halves.
  For the main strategy's shares overlay this would not change anything (a QQQ overlay already gets 0 weight).
