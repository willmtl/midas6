# Breakout call spread sleeve (GLD and 25 other ETFs), perfected: refuted

Date: 2026-12-24. Script: `engine/experiments/breakout_call_spread.py`. Lead #19 in
`engine/RESEARCH_LOG.pending.md:82-86` (`wheel_gld_spread.py`).

## Verdict: refute

The breakout call spread does not survive real bid/ask fills on a wider sample.
A 30-session (or 20-250 session) closing high beats a matched placebo (the same spread
opened on any free day) by about 5 points of median return on debit. But the median trade
still loses about 25% of the debit after fills, in-sample and out-of-sample, in
360 of 360 variants without a cost filter. The original GLD gain comes only from the
2024-26 gold boom, and the placebo (always holding a GLD call spread) captures it too.

## Method

- Universe: 26 ETFs with chain_eod on disk.
  - Metals and energy: GLD SLV GDX USO UNG XLE XOP.
  - Rates, credit and FX: TLT HYG FXE.
  - International equity: EEM EFA EWJ EWZ FXI.
  - US equity: SPY QQQ IWM DIA SMH KRE XLF XLI XLK XLP XLV.
  - Period 2020-01 to 2026-12. In-sample is 2020-2023; out-of-sample is 2024 onward.
- Signal: adjusted close at an n-session high at the prior close. Entry at the next close.
  Buy the call nearest spot×(1+lo) at the ask and sell the call nearest spot×(1+w) at the
  bid, on the expiry nearest dte. Exit after `hold` sessions (long bid − short ask), always
  before expiry. One spread per ETF at a time.
- Cost filter `maxcost`: the round-trip leg spreads (ask−bid of both legs) divided by the
  mid debit, measured at entry.
- Quotes: 16:15 EOD chain_eod. 15:50 quotes exist only for QQQ/SPY/IWM/XLK, so the 15:50
  check is **blocked** (no GLD or commodity 15:50 history on disk). EOD spreads are wider
  than at 15:50, so the fills here are conservative.
- Grid, picked on in-sample only: n (20,30,55,100,250) × dte (21,35,50) × lo (0,.02) ×
  w (.03,.05,.08) × hold (10,20,30) × maxcost (.15,.3,none), skipping hold ≥ 0.8×dte.
  That is 360 breakout variants plus 72 matched placebos (n=0). An earlier 180-variant
  grid without the cost filter had the same result: 0% of variants had an in-sample
  median > 0.

## Results: return on debit per trade (real fills)

Share of variants with a positive median:

| maxcost | IS median > 0 | OOS median > 0 | IS edge vs placebo > 0 | OOS edge > 0 |
|---|---|---|---|---|
| 0.15 | 11% | 7% | 93% | 49% |
| 0.30 | 0% | 0% | 97% | 82% |
| none | 0% | 0% | 86% | 89% |

Median across variants by breakout length:

| n | IS median | IS edge | OOS median | OOS edge |
|---|---|---|---|---|
| 20 | −0.29 | +0.05 | −0.24 | +0.03 |
| 55 | −0.25 | +0.10 | −0.23 | +0.05 |
| 250 | −0.25 | +0.06 | −0.24 | +0.05 |

Plateau region: n ≥ 100, dte 50, lo +2%, w +3%, hold 20, maxcost 0.15.
Best in-sample variant at the plateau: n 250. It decays out-of-sample:

| variant | IS median | OOS median | IS ex-top-10% | OOS ex-top-10% |
|---|---|---|---|---|
| n 250 | +0.32 | −0.13 | +0.04 | −0.13 |
| n 100 | +0.17 | +0.02 | −0.09 | −0.13 |

### Chosen in-sample plateau rule

Rule: n100 dte50 lo.02 w.03 hold20 maxcost.15. 120 trades on 14 ETFs.

| | IS | OOS |
|---|---|---|
| mean / median | +0.03 / +0.17 | +0.00 / +0.02 |
| ex top 5 | −0.09 | −0.12 |
| ex top 10% | −0.09 | −0.13 |
| at mid, median | +0.32 | +0.29 |
| no gold/silver/miners, median | +0.23 | −0.13 |
| placebo, median | −0.13 | −0.10 |

- At mid the trade is positive; the bid/ask eats the whole edge.
- Per ETF, the in-sample gains are SPY (+6.3) and QQQ (+2.7); IWM gives −5.1.
- Out-of-sample, GLD gives +3.3, while QQQ (−1.3) and IWM (−1.7) lose.

### Original GLD rule (n30 dte35 ATM w.05 hold20)

| | IS (23 trades) | OOS (16 trades) |
|---|---|---|
| mean / median | −0.10 / −0.40 | +0.65 / +0.85 |
| ex top 5 | −0.51 | +0.17 |
| ex top 10% | −0.28 | +0.53 |
| worst 5 | −0.96 | −0.55 |
| placebo (any free day) mean / median | +0.02 / −0.46 | +0.23 / −0.18 |

Sum of return on debit per year: 2020 −1.2, 2021 +0.1, 2022 +3.1, 2023 −4.3, 2024 +1.6,
2025 +6.2, 2026 +2.5.

## Sleeve on the live stack

The live stack is the wheel + bull put + triple weekly calendar + monthly put spread with
take profit 4x, from `stack_equity.csv`. Sleeve P&L is marked at mid daily; k is the
equity share spent on each spread's debit. Each cell gives CAGR / Sharpe / maxDD.

| mix | all | IS | OOS | corr |
|---|---|---|---|---|
| stack alone | 44.9 / 2.36 / −11.0 | 46.8 / 2.53 / −7.3 | 42.5 / 2.17 / −9.2 | |
| + GLD original 2% (5 slots) | 48.0 / 2.34 / −11.4 | 45.1 / 2.29 / −9.1 | 51.8 / 2.39 / −10.5 | 0.05 |
| + GLD placebo 2% | 47.9 / 2.27 / −12.1 | 46.5 / 2.27 / −9.0 | 49.7 / 2.27 / −10.1 | 0.04 |
| + plateau rule 1% (5 slots) | 45.7 / 2.17 / −14.4 | 47.8 / 2.43 / −8.5 | 43.0 / 1.90 / −12.6 | 0.24 |
| + plateau rule 2% (5 slots) | 46.1 / 1.91 / −18.3 | 48.5 / 2.23 / −12.2 | 43.0 / 1.62 / −18.3 | 0.24 |

- The GLD sleeve hurts in-sample (Sharpe 2.53 to 2.29) and helps only out-of-sample, as
  does an always-on GLD call spread. That out-of-sample gain is gold beta, not the signal.
- The cross-ETF plateau rule lowers Sharpe and deepens drawdown in every period. It
  correlates 0.24 with the stack, since most of its trades are on SPY/QQQ/IWM.

## Exact best rule (for the record, not adopted)

Rule: ETF adjusted close at a 100-session high. Next close: buy the call about 2% OTM at
the ask and sell the call about 3% OTM at the bid, on the expiry nearest 50 DTE (35-75).
Enter only if (ask−bid of both legs) / mid debit ≤ 0.15. Exit after 20 sessions at long bid
− short ask. Size 1% of equity per spread, at most 5 open.

## Blocked / not tried

- 15:50 fills for GLD/SLV/commodity ETFs: no chain_1550 on disk. Fetching all GLD days
  from ThetaData would take hours under the one-session limit, and it would not reverse a
  result that holds even at mid out-of-sample on non-gold ETFs (−0.13 median).
- Years before 2020: no chains on disk.
- Variants tried: 360 + 72 placebo + 180 (first grid) + 2 sleeve runs.
