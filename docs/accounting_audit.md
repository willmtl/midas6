# Backtest accounting and benchmark audit

## What changed

This review covers the daily [backtest](../engine/backtest.py), [portfolio ledger](../engine/portfolio.py) and [performance metrics](../engine/metrics.py) at baseline 3923333. Nine synthetic regression tests failed on that revision and passed after the corrections. A tenth test checks a split during a quote outage. No historical market dataset or brokerage account was used for these reproductions.

The largest difference in the synthetic cases was a false 49.5% portfolio loss when the reserve ETF split. This example demonstrates the failure mode. Its size does not estimate the impact on a historical Midas run.

### Changes that can affect equity or trades

| Scenario | Reproduction | Corrected behavior |
|---|---|---|
| Reserve ETF split | Start with 100,000 and a 1% cash buffer. Invest 99,000 in 990 shares at 100. A 2-for-1 split takes the quote to 50. The original reserve still held 990 shares, leaving 50,500 of equity. | Apply the split to both the traded ticker and the separate reserve position. The reserve holds 1,980 shares worth 99,000. Cash remains 1,000. |
| Missing quote on the effective date | Repeat the split but omit the first post-split price. A pre-split price of 100 would double the marked value if paired with the new quantity. | Convert the last known price to 50, defer reserve rebalancing without a current quote and verify that equity stays at 100,000 across all three observations. |
| Crossed option market | A bid of 3 and ask of 2 produced a negative spread that satisfied a maximum-spread filter. | Reject crossed or nonfinite markets during selection and retrieval. An opening sale needs a positive bid. A zero bid with a positive ask can still support a closing quote. |
| Invalid transaction inputs | Nonfinite share quantities, invalid prices, unknown option rights and negative strikes could reach the ledger. | Reject the tested cases before cash, positions or fee rows change. A rejected instruction should leave the previous state intact. |
| Repeated buyback | Sell one put for 2 and buy it back for 1 with fees disabled. The second close attempt previously changed cash before raising a missing-position error. | Verify the position and ask first. The second attempt raises an error while cash remains 100,100 and the ledger retains four rows including zero-fee entries. |
| Current report session | The earnings engine returns zero for the reaction session and None for no upcoming event. A truth-value fallback treated both as 99 sessions away. | Distinguish zero from missing in the five-session stress report and 30-session combined budget. Ten shares at 100 under a 10% shock contribute 100 of stress, or 0.1% of 100,000. This can affect sizing when event budgets apply. |

### Changes to reported risk and attribution

| Scenario | Reproduction | Corrected behavior |
|---|---|---|
| Unquoted short put | Sell one 100-strike put for 2. Spot later falls to 90 and the ask is unavailable. Equity included a 1,000 liability while the ticker detail showed zero. | Both views use the same signed marks. Cash of 100,200 plus the −1,000 option mark yields 99,200. Intrinsic value remains an estimate that excludes time value. |
| Missing stock close | Hold ten shares last priced at 100. With a missing next close, equity carried the previous price but stock detail and gross exposure became undefined. | Stock detail carries 1,000, and gross exposure is 1% of 100,000. A carried valuation does not establish executable liquidity. |
| Different return intervals | Benchmark levels are 100, 110, 90, 108. The strategy holds the benchmark but omits the second observation. Comparing 100→90 with 110→90 mismatches return windows. | Align levels to the strategy calendar before computing benchmark returns. Identical observed paths now give beta 1. Annualization still assumes daily observations. |
| Missing benchmark close | Omit the benchmark's second mark while preserving all four dates. Implicit forward filling manufactured a flat interval followed by a catch-up move. | Exclude both intervals that require the missing endpoint. Only one pair remains in this example, so beta and alpha are unavailable. |

## How to verify

Run these commands from the repository root after installing dependencies.

```powershell
python -m pytest engine/tests/test_accounting.py -q
python -m pytest engine/tests backend/test_forward_score.py -q
```

The [synthetic fixtures](../engine/tests/test_accounting.py) use zero transaction costs and a 100,000 starting balance to isolate accounting behavior. The broader suite includes separate fee, assignment, expiry and execution cases.

For a historical comparison, save the original reports and input hashes before rerunning. Use the same date range, data snapshot, policy, capital, fees and random seed. Write new output to a distinct directory.

1. Identify whether the policy held the reserve across a split, used the combined event budget or saw invalid option quotes. Record dates and quantities. These cases can change later holdings.
2. Compare daily cash and positions before comparing summary ratios. At the first divergence record submitted orders, fills, corporate actions, asset prices and option marks. Distinguish altered orders from changes to reporting alone.
3. Reconcile equity to cash plus stock marks plus signed option marks. Check gross exposure separately because put collateral differs from the option's market value. Flag carried and estimated marks for the outage study.
4. Rebuild the set of paired strategy and benchmark return dates. Save excluded dates and reasons. Compare alpha, beta and capture ratios on the same sample before drawing conclusions about the policy.
5. Record what changed, what stayed constant and what could not be reproduced. Do not infer an improvement in returns from passing accounting tests.

## Remaining questions

The checks do not establish fair value during a quote outage, cash-in-lieu for fractional split entitlements, nonstandard option deliverables or the availability of prices during trading halts. The engine's intrinsic fallback can still understate a short option's economic liability. The strategy runner also catches some order rejections without a persistent reason. Experiments 53–60 in the [guide](experiment_guide.md) describe how to measure these limits.
