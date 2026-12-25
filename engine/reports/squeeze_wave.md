# Short-squeeze way in at the market level (squeeze waves): refuted

**Verdict: refuted.** Squeezes cluster, so this waits for a wave instead of picking the name. Rule: once the most-shorted basket
starts beating the market, hold it. It fails walk-forward. Script: `engine/experiments/squeeze_wave.py`, output `squeeze_wave.txt`.

## Setup
- Basket: equal weight of the top 10% by short interest / shares (close >= $1, 20-session dollar volume >= $1M, no split), refreshed
  daily from the day before; median 162 names a day, 2020+.
- Wave signal: the basket beat the eligible universe by >= 3/5/10/15% over the last 5/10/20 sessions. Hold 5/10/20 sessions, one
  position at a time. Judged raw and hedged (minus the equal-weight universe). Cost 0.5% round trip (+0.2% for the hedge).

## Results
- Always-on basket: CAGR IS +12.4% (universe +8.0%, hedged +6.8%); OOS +12.2% (universe +14.0%, hedged +0.8%). The excess is gone after 2023.
- Walk-forward (best config on all earlier years, traded the next year):

| leg | n | median | mean ex-top 5% | without best 3 | median ex-2021 |
|---|---|---|---|---|---|
| raw | 26 | +0.7% | -0.8% | -1.5% | -1.9% |
| hedged | 27 | -0.1% | -0.3% | -0.5% | -0.1% |

- Hedged IS-best (10 sessions >= 5%, hold 20): IS median +5.9% (n 12), OOS -2.8% (n 14). Flips.

## Takeaway
Wave momentum in the most-shorted basket is a 2020-21 effect. It does not carry into 2024+.
