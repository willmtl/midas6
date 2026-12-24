# Debt-ceiling bill kink and SPY put-spread timing (list 8 #5)

Script: `engine/experiments/debt_ceiling_bills.py`. Output: `debt_ceiling_bills.txt`. Bill data: `engine/.cache/list8/tbill_2011..2025.csv`, the Treasury daily bill rates (coupon equivalent).

## Setup
- **Kink:** the yield of the bill maturing just after the projected X-date minus the one maturing before it. It is computed from Treasury constant-maturity tenors (4/6/8/13/17/26/52 wk), less that tenor pair's median spread over the 250 sessions before the impasse.
- **Data gap:** per-CUSIP prices (TreasuryDirect FedInvest) returned 403.
- **Signal:** the first day the abnormal gap ≥ 15 bp.
- **Score, per impasse:** SPY return and max drawdown from the signal to the resolution, against the period before the signal. Impasse start, X-date projections and resolution dates are from the public record.

## Per impasse

| impasse | max abnormal gap | signal | SPY after signal (ret / maxDD) | what drove the drawdown |
|---|---|---|---|---|
| 2011 (X 08-02) | 2 bp | none | whole impasse −5.8 / −7.3 | downgrade came after resolution |
| 2013 (X 10-17) | 2 bp | none | +3.8 / −6.0 | |
| 2015 (X 11-03) | 18 bp | 2015-08-07 | +1.2 / −11.1 | China devaluation, Aug 2015 |
| 2017 (X ~10-02) | 17 bp | 2017-07-25 | −0.3 / −2.1 | |
| 2019 (X ~09-06) | 3 bp | none | +4.7 / −6.6 | |
| 2021 (X 10-18, 12-15) | 2 bp | none | +6.6 / −5.4 | |
| 2023 (X 06-01/05) | 132 bp | 2023-03-27 | +7.9 / −2.6 (stack +1.4 / −0.9) | |
| 2025 (X ~08-15) | 26 bp | 2025-01-21 (day 1) | +3.7 / −19.0 (stack +30.9 / −7.5) | April-2025 tariffs |

Reference: across all 40-session windows 2011-25, SPY's median maxDD is −4.1% and the 25th percentile −6.8%.

## Verdict
**Refuted with too few events, and confounded. Options were not priced.**
- The kink fired in 4 of 8 impasses.
- Only two signals were followed by drawdowns where SPY put spreads would have paid: 2015 and 2025. Both were driven by unrelated shocks (the China devaluation, tariffs), not the impasse.
- The 2025 signal fires on day 1, partly because the bill curve's shape shifted from Fed cuts against the pre-impasse baseline.
- The biggest kink by far (2023, 132 bp) was followed by SPY +7.9% with a −2.6% drawdown.
- In-sample (2021, 2023) the kink either didn't fire or preceded a rally. OOS (2025) depends on a single tariff event.

## Limits and what would unblock it
- Constant-maturity tenors can't place a "before X" bill in the last 4 weeks before the X-date. That is when the kink peaks (for example, late July 2011 and October 2021), so those impasses show no signal by construction.
- A proper test needs daily per-CUSIP bill prices. Sources: FedInvest (403 from here; try from a browser), WSJ/Bloomberg bill quotes, or the auction results' when-issued yields.
- Even with better data, there are 8 impasses in 15 years, only 3 of them inside the stack era. That is too few to tune a hedge rule.
