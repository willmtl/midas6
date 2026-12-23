# Weekend IBIT put spread for BTC trend exposure

**Prior work:** `night_day_misc.md`.

**Idea:** IBIT is closed over the weekend while BTC trades. Hedge the BTC 20d-trend sleeve with a Friday→Monday IBIT 95/90 put spread.

**Test:** `engine/experiments/btc_weekend_hedge.py`, output in `btc_weekend_hedge.txt`.
- Data: BTC-USD daily from yfinance, 2017-2026, trend-on days only (BTC > its level 20 days earlier).
- Compares Friday→Monday windows with same-length Tuesday→Friday windows.
- Values the put spread at intrinsic.

**Result:** The weekend left tail is not fatter than the weekday tail.

| window | era | n | p5 | share ≤ −5% | other |
|---|---|---|---|---|---|
| weekend | 2017-19 | | −6.4% | | |
| weekend | IS 2020-23 | | −7.3% | 11.5% | |
| weekend | OOS 2024+ | 74 | −4.7% | 5.4% | worst −12.1% |
| weekday | 2017-19 | | −9.6% | 22.6% | |

- The 95/90 spread pays an average of 0.10% of notional per OOS weekend (IS 0.30%).
- A rough Black-Scholes price for a 1-week 95/90 spread at 50% IV is about 0.8% of spot. This is an estimate, not a quote.
- The spread pays back less than an eighth of that estimated premium.

**Verdict:** Refuted.
- IBIT options only exist from 2024-11, so there is no IS period on options.
- The BTC trend sleeve is not live (RESEARCH_LOG (99)).
