# Discounted cash flow gate on the main strategy (2026-12-26)

User: "lets try discounted cash flow as a gate/technique on top of all our other working techniques".
Script: `engine/experiments/dcf_gate.py`, raw output `reports/dcf_gate.txt`. Verdict: **rejected**, no gate beats the main mix.

## Setup
- Where it can apply: only the two stock-picking legs of the main strategy (shares leg = pullback10 swing entries, buyback
  authorization day trade). The stack (QQQ options), BTC legs, noise band, bull call are not single companies.
- DCF fixed before looking (no fitting): TTM free cash flow (SEC companyfacts, only quarters filed before the decision day),
  10 years growing at TTM revenue YoY clipped 0..15% fading to 3%, terminal 3%, discount 10% (8% / 12% read too), + cash - debt.
  VP = value / market cap (previous close x last reported shares, split-corrected; median 1.06 of the buyback panel's market cap).
- Data: 339 of 381 tickers have SEC facts; 36% of shares trades and 39% of buyback trades lack a usable DCF (kept in every gate).
- Main mix re-run with the IS Sharpe >= 3.1 weights fixed; freed capital goes to the stack as in mix_sweep.

## Per trade (tails, not means)
| leg / bucket | n | median | win | p10 | IS / OOS median |
|---|---|---|---|---|---|
| shares, all | 171 | +15.0% | 82% | -3.6% | +15.4 / +13.6% |
| shares, VP >= 1 (cheap) | 35 | +15.3% | 83% | -2.6% | +15.5 / +12.2% |
| shares, VP < 1 | 75 | +13.1% | 81% | -5.8% | +13.1 / +12.4% |
| shares, no DCF data | 61 | +20.0% | 84% | -3.1% | +20.0 / +17.9% |
| buyback, all | 513 | +0.35% | 57% | -3.2% | +0.23 / +0.45% |
| buyback, VP >= 1 | 138 | +0.28% | 57% | -4.1% | +0.29 / +0.22% |
| buyback, VP < 0.5 (expensive) | 83 | +0.81% | 63% | -2.8% | +1.11 / +0.65% |

Cheap shares trades lose a bit less in the left tail (p10 -2.6% vs -5.8%) but the best bucket is trades with no DCF at all.
Buyback trades run the wrong way for DCF: expensive names do better. Buyback sum ex top 10% of trades is negative in every bucket.

## Main mix (full CAGR / Sharpe / DD | OOS CAGR / Sharpe | ex best 10 days)
| variant | full | OOS | ex best 10 |
|---|---|---|---|
| main mix as is | 67.5 / 2.98 / -12.5 | 55.3 / 2.80 | 55.1 |
| shares gated VP >= 1 | 66.0 / 2.91 / -12.0 | 54.2 / 2.75 | 53.2 |
| buyback gated VP >= 1 | 66.2 / 2.95 / -12.3 | 55.0 / 2.81 | 54.0 |
| both gated VP >= 1 | 64.8 / 2.88 / -12.1 | 54.0 / 2.76 | |
| both gated VP >= 0.5 | 65.2 / 2.91 / -11.5 | 54.0 / 2.77 | |
| shares gated FCF > 0 | 67.1 / 2.95 / -12.5 | 55.2 / 2.80 | |
| buyback gated VP < 1 | 66.0 / 2.91 / -11.9 | 50.5 / 2.60 | 53.6 (IS 79.2 / 3.14: IS-only) |

Every gate costs CAGR and Sharpe; the only drawdown gain is 0.5-1 point. Reverse gate (buy expensive) wins IS, fails OOS.

## Caveats
- Simple one-size DCF: banks / insurers / REITs get meaningless FCF; no sector discount rates. A better DCF would not change
  that the gated-out trades were profitable (pullback10 wins 82% regardless of valuation).
- 36-39% of trades have no DCF (no XBRL, short history); a gate that dropped them would hurt more (best shares bucket).
- Not tested: DCF on QQQ as a whole (index FCF yield vs rates) as a stack gate; needs point-in-time constituent weights.
