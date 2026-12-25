# Noise-band momentum: can it be made always positive? (2026-12-25)

Script: `engine/experiments/noise_band_positive.py`, raw output `noise_band_positive.txt`.
Goal "always positive" made measurable: no negative year or quarter, positive without its top 5% of days, holds in IS 2020-23 and OOS 2024+.
Base = paper rule, hourly checks, 0.3 bp a side, QQQ, 930 days. Filter thresholds fixed from IS only.
Sharpe here is over every session (flat days count as 0), so lower than the 1.96 quoted in noise_band_tails.md; compare within this table only.

## Stand-alone

| variant | Sharpe IS / OOS | sum | without top 5% days | negative years | negative quarters | negative months | worst quarter |
|---|---|---|---|---|---|---|---|---|---|
| base | 1.59 / 1.22 | +87% | -11% | 0/7 | 5/28 | 33% | -2.2% |
| skip day after big prior-day move (IS 80% quantile) | 2.17 / 1.45 | +99% | +20% | 0/7 | 3/28 | 24% | -2.8% |
| own-trend 20d > 0 | 0.92 / 0.56 | +36% | -19% | 2/7 | 12/28 | 51% | -2.5% |
| own-trend 60d > 0 | 1.54 / 0.99 | +69% | -5% | 1/7 | 6/28 | 31% | -1.6% |
| skip-big + own-trend 60d | 2.22 / 1.38 | +86% | +26% | 0/7 | 3/28 | 22% | -1.6% |
| long only | 1.75 / 0.44 | +48% | +3% | 1/7 | 9/28 | 39% | -1.4% |
| short only | 0.60 / 1.27 | +39% | -11% | 1/7 | 9/28 | 46% | -3.7% |

Base negative quarters: 2020Q4 -0.9%, 2023Q4 -1.3%, 2024Q1 -1.1%, 2025Q3 -2.1%, 2026Q3 -2.2%.

## Portfolio view (full mix + noise-band stream)

| variant | Sharpe IS / OOS | without top 5% days | negative quarters | negative months | worst quarter | best quarter | CAGR / Sharpe / max DD |
|---|---|---|---|---|---|---|---|
| mix alone | 3.30 / 2.61 | +102% | 1/28 | 10% | -0.6% | +28.6% | 60.0% / 3.02 / -9.7% |
| mix + 0.3 base | 3.50 / 2.73 | +117% | 0/28 | 9% | +1.0% | +28.9% | 65.9% / 3.18 / -9.7% |
| mix + 0.3 skip-big | 3.57 / 2.75 | +122% | 0/28 | 9% | +2.0% | +29.4% | 66.9% / 3.23 / -9.7% |
| mix + 0.5 skip-big | 3.70 / 2.80 | +133% | 0/28 | 9% | +2.6% | +29.9% | 71.7% / 3.33 / -9.7% |

## Verdict
- Stand-alone it cannot be made quarter-positive. The best filter, skipping the day after a big prior-day move, fixes the tail problem (without top 5% days: -11% to +20%) and cuts negative quarters from 5 to 3, but 3/28 stay negative. Adding the 60-day own-trend gate trims the worst quarter (-2.8% to -1.6%) without removing any more negative quarters. The 20-day own-trend gate hurts; side-only versions are worse.
- "Always positive" holds only as a sleeve: full mix + 0.3 or 0.5 weight of the skip-big stream has 0/28 negative quarters and 0/7 negative years, worst quarter +2.0% / +2.6%, IS and OOS. The noise band also removes the mix's only negative quarter. About 9% of months stay negative; positive every month is not reachable.
- Caveat: the skip-big filter was found on the full sample earlier (noise_band_skipbig.md), so OOS is not clean. The clean test is the live paper run.

## Long-only version (the user does not short, 2026-12-25)

| variant | Sharpe IS / OOS | without top 5% days | negative years | negative quarters | worst quarter | CAGR / Sharpe / max DD in the mix |
|---|---|---|---|---|---|---|
| long only, alone | 1.75 / 0.44 | +3% | 1/7 | 9/28 | -1.4% | |
| long only + skip-big, alone | 2.05 / 0.90 | +20% | 0/7 | 5/28 | -1.2% | |
| mix alone | 3.30 / 2.61 | +102% | 0/7 | 1/28 | -0.6% | 60.0% / 3.02 / -9.7% |
| mix + 0.3 long skip-big | 3.43 / 2.59 | | 0/7 | 1/28 | -0.2% | 64.0% / 3.08 / -9.7% |
| mix + 0.5 long skip-big | 3.49 / 2.57 | +114% | 0/7 | 0/28 | +0.1% | 66.7% / 3.10 / -9.6% |
| mix + 0.3 skip-big (both sides) | 3.57 / 2.75 | +122% | 0/7 | 0/28 | +2.0% | 66.9% / 3.23 / -9.7% |

- Long-only loses most of the value: OOS Sharpe 0.90 alone, and in the mix OOS Sharpe falls below the mix alone (2.59 / 2.57 vs 2.61). The CAGR gain is extra long exposure on top of a long-heavy mix, not diversification.
- The short side is what diversifies the mix. Shorts are intraday only (closed at the bell, QQQ easy to borrow).
- Verdict: long-only is not worth adding. Either allow intraday-only QQQ shorts for this one rule, or skip it.
