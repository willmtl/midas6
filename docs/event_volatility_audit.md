# Earnings and volatility input audit

## Scope and evidence

Baseline b396273. The review covered [earnings session mapping and event moves](../engine/events.py), [volatility calculations](../engine/vol.py), and their use in the [daily backtest](../engine/backtest.py) and [post-earnings study](../engine/experiments/post_earnings.py). The examples below are controlled inputs. They do not estimate how often a historical strategy encountered these cases.

The first 12 offline cases produced 11 failures and one passing control on the baseline. The passing control recovered an ordinary put's volatility and delta from a synthetic price. Three more checks cover calendar boundaries, equivalent timestamps and the exact smoothing calculation.

## Earnings history and risk

### A missing reaction could erase a valid downside estimate

Use four completed earnings reactions of −50%, 0%, 0% and 0%. With linear interpolation the fifth percentile is −42.5%. The test uses a 10% minimum shock. When the fifth report has no usable close, including its undefined return in the quantile calculation made the estimate disappear and the sizing logic fall back to 10%.

The revised calculation retains the event in the timing calendar but admits a historical return only when both closes are finite and positive. The four valid observations still imply a 42.5% shock. Three valid observations remain insufficient under the default four-report minimum. The estimate is computed using only reactions through the decision session.

**Interpretation.** The fallback can materially affect the allowed position size. For 10,000 of simple stock exposure, the two shock assumptions imply losses of 4,250 and 1,000. An option position needs its own payoff calculation. Missing or zero prices can also reflect distress. Reconcile those records against delisting and corporate-action evidence before concluding that the remaining sample is representative.

### The beginning of a price series can create a false report

An announcement years before the first observed bar could previously map to index zero. This can change the opening days' trading restrictions. The new boundary check uses the preceding US equity session. For a series beginning Monday, a Friday after-close release can belong to Monday. A Friday premarket release belongs to Friday and is excluded. When Friday is a holiday, the previous session can be Thursday.

The code uses XNYS for this boundary and retains the existing after-close assumption when timing is unknown. It does not reconstruct issuer-specific halts or independently verify the vendor's release time. Experiment 62 measures sensitivity to that assumption.

## Option chain quality

| Input | Baseline result | Updated result |
|---|---|---|
| Spot 100, only a call at 100, call and put at 101 with mids 1 and 2 | No straddle because the nearest single leg lacked its counterpart | Select the nearest complete pair. The straddle proxy is 3% of spot. |
| Bid 4 and ask 2 | A positive bid could pass despite the inverted market | Remove the crossed leg. If no pair survives, leave the estimate unavailable. |
| Complete pairs equally far from spot | File ordering determined which strike won | Choose the lower strike on an exact tie. Use the median midpoint for duplicate observations of the same right at that strike. |
| One usable expiration | A single straddle cannot identify two variance components | Return the straddle proxy and leave the two-expiry estimate unavailable. |

The estimator still uses the first two eligible expirations and the put's implied volatility for each variance input. It does not search later expirations to replace a completely unusable first chain. The nearest complete strike may be far from spot. Record that distance and use a synchronized snapshot per chain. A median across different timestamps is not a tradable quote.

## Volatility inputs

### American option tree

- A scalar input previously failed when the implementation indexed it as a vector. Broadcast inputs now run through a flat contract array and return to the original shape. The tests compare a scalar contract with matching cells in a two-dimensional strike grid.
- An impossible price could produce an unavailable implied volatility and a finite delta calculated using an internal 30% placeholder. Both outputs now remain unavailable for failed inversions. The ordinary-price control checks recovery of a 32% input across three put strikes.
- The daily backtest already drops missing implied volatility from its surface. Check original output before attributing a strategy change to the invalid delta alone.

### Time to expiration

The year-fraction helper now handles individual timestamps, Series and DatetimeIndex inputs. Naive times are interpreted as New York wall time. A date-only expiry assumes 16:00 New York. An explicit timezone-aware expiry retains its actual instant. On 18 December 2026, 14:00 and 15:00 New York correspond to 7,200 and 3,600 seconds before the ordinary close.

Pass explicit aware timestamps for early or product-specific closes. The helper does not infer shortened sessions from a date. In particular, a timezone-aware midnight value means midnight. Callers with a date label must provide a date or the intended cutoff.

### Simultaneous volatility observations

The reference mean and scale use previous sessions for the same right, delta bucket, maturity bucket and slot. The previous smoothing loop treated each row within a time slot as if it arrived later than the preceding row. Reordering simultaneous contracts therefore changed the result.

The new calculation uses one mean score per slot to update smoothing history. Each current contract is blended with the previous slot's smoothed value. For span three, two first-slot scores of 1 and 3 give a prior of 2. A second-slot score of 4 becomes 3. Swapping 1 and 3 leaves that result unchanged. Inputs must still be chronological across slots. Missing current scores stay missing. Smoothing is disabled in the existing [intraday timing study](../engine/experiments/iv_timing.py).

## Reproduction and historical comparison

From the repository root with the project dependencies installed, run:

```powershell
python -m pytest engine/tests/test_event_inputs.py -q
python -m pytest engine/tests backend/test_forward_score.py -q
```

For a historical check, keep the original input snapshot, commit, calendar version, strategy parameters and output directory. Generate revised output separately.

1. Join both runs by issuer, report identifier and quote timestamp. Count changes to reaction date, eligible return count, downside estimate and phase. Keep previously missing estimates as a separate group.
2. For each changed straddle, save all candidate strikes, both quote sides, the chosen pair, time to expiry and volatility inversion status. Compare common events separately from newly eligible events.
3. Identify the first changed decision, then reconcile order quantity, fill assumptions, cash and subsequent exposure. Report valuation-only changes separately from trades that actually differ.
4. Repeat the quote-order test after shuffling within each time slot. Compare by stable contract identifier. A change caused only by file order is a failed control.
5. Record remaining uncertainty and follow-up work in [experiments 61–68](experiment_guide.md). Historical performance and broker behavior were not validated by these tests.
