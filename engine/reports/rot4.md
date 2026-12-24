# Simple rotation momentum, SPY / TLT / EFA / EEM (YouTube short mZeD3V_NKVw, Quantified Strategies)

- Claim: $100k in 2002 grew to $1.4M, 13.1%/yr, though it "slowed down over the last 6 years".
- Rules: the short doesn't state them, so I used the standard version. At each month-end, hold the ETF with the best 3-month total return for the next month (1/6/12-month variants as a sensitivity check). Costs: 5 bp per switch.
- Script: `engine/experiments/rot4.py`. Raw output: `engine/reports/rot4.txt`.

| Sharpe / CAGR | all 2003-26 | 2003-19 | IS 2020-23 | OOS 2024+ |
|---|---|---|---|---|
| SPY buy & hold | 0.58 / 9.4% | 0.53 / 8.1% | 0.54 / 10.3% | 0.97 / 15.5% |
| best 3m | 0.67 / 11.5% | 0.80 / 14.0% | 0.33 / 4.7% | 0.44 / 6.6% |
| best 1m / 6m / 12m (all) | 0.42 / 0.42 / 0.39 | | | |

- Replicates the claim roughly: 11.5% CAGR vs the claimed 13.1%.
- The whole edge is 2003-19, mostly the EEM boom and the 2008 rotation into TLT. Since 2020 it trails SPY in both the IS and OOS periods, at every lookback except 6m/12m OOS (0.77 / 0.71, still below SPY's 0.97).
- Only the 3-month lookback beats buy & hold over the full period. The 1/6/12-month variants are worse than SPY: the result is parameter-fragile.
- Picks: EEM 34%, SPY 27%, TLT 25%, EFA 13%.

## Verdict
REFUTED as a current edge. It is a 2003-19 artifact and the same family as the Faber/Keller TAA already refuted in `keller_taa.py`. Not tested in the mix: a monthly long-only ETF switcher below SPY can't add to a Sharpe-3 stack.
