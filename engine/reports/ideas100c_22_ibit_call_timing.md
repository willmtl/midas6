# Idea 22: IBIT weekly call sold at 09:45 after an overnight BTC jump (2026-12-26)

Idea 22 of [new_ideas_2026-12-26b.md](new_ideas_2026-12-26b.md) (master #247). Rule: if BTC moved more than 3% since the
prior 16:00, sell the weekly 0.20-delta IBIT covered call at 09:45 (to catch the implied-volatility pop) instead of 15:50.
Kill: credit gain below 1% of the premium.

Parent: the IBIT covered-call lead (idea 47: a 0.20-delta ~7-day call every Friday the BTC sleeve legs are held), 60.9% / 2.68
vs the rerun main strategy at 60.3 / 2.66 ([ideas100c_18_19_21_23_24_ibit_calls.md](ideas100c_18_19_21_23_24_ibit_calls.md)).
Script: `engine/experiments/ideas100c/n22_ibit_timing.py` (runs the `bh.py` harness).

**Out of sample only.** IBIT options start 2024-11, so the in-sample years 2020-23 are identical by construction and the
harness goal test always shows "FAIL (IS)" for these variants.

## Method

- Data: `engine/.cache/chain5m/IBIT` (5-minute whole-chain quotes, 2024-11-19..2026-12-22). All 102 settled Fridays
  2024-11-22..2026-12-04 have a 5-minute chain for the lead's expiry (the 5-9 day expiry nearest 7 days).
- No IBIT intraday bars are on disk, so spot at each mark comes from put-call parity (median of the 3 strikes where call mid
  minus put mid is smallest). Check: at 15:50 the parity spot is within 0.11% (median) of the 16:00 close.
- At each mark (09:35, 09:45, 10:00, 10:30, 12:00, 15:50), the script computes Black-Scholes implied volatility and delta from
  the 5-minute mid and picks the call nearest 0.20 delta in the same expiry. The credit is the bid. As a fill sensitivity it
  also uses the 0.68 fill: mid minus 0.68 x (mid minus bid).
- Cycle P&L per share = credit minus intrinsic value at the expiration close, in bp of the sale-day close. The denominator is
  the same at every time, so the stock leg cancels.
- BTC overnight move = BTC hourly (crypto1h, price at the latest hour start at or before the mark) vs 16:00 of the prior IBIT
  session. It correlates 0.90 with IBIT's own gap at 09:45.

## Results: 09:45 vs 15:50 (credit at the bid; the 0.68 fill gives the same numbers within 1 bp)

The lead's 15:50 pick from the 5-minute chain has a median delta of 0.193, implied volatility of 39% and a bid-ask spread of
8.0% of the mid.

"Credit gain" is (09:45 credit / 15:50 credit - 1). "Diff" is the 09:45 cycle P&L minus the 15:50 cycle P&L, per cycle, in bp
of the sale-day close.

| Fridays | n | credit 09:45 vs 15:50 (bp) | credit gain, median | volatility change | diff p10 / p25 / median / p75 / p90 (bp) | hit | diff sum | sum without best 10 |
|---|---|---|---|---|---|---|---|---|
| all | 102 | 61 vs 57 | +8.7% | +1.6 pts | -9 / -1 / +5 / +11 / +18 | 65% | +4.76% | +0.42% |
| BTC > +2% | 18 | 66 vs 61 | +10.0% | +1.9 | -9 / +1 / +6 / +10 / +22 | 72% | +1.27% | -0.33% |
| **BTC > +3% (the rule)** | **8** | 71 vs 63 | **+10.0%** | +3.2 | +3 / +4 / +6 / +17 / +22 | 88% | +0.88% | 0.00% (1 left) |
| BTC > +5% | 2 | 102 vs 77 | +34.7% | +7.1 | +19 .. +31 | 100% | +0.50% | n/a |
| BTC < -2% | 15 | 73 vs 64 | +9.1% | +2.7 | -8 / +0 / +6 / +14 / +18 | 67% | +0.95% | -0.30% |
| BTC < -3% | 8 | 73 vs 69 | +8.7% | +3.3 | -6 / -1 / +7 / +10 / +16 | 62% | +0.46% | -0.10% |
| BTC < -5% | 1 | 73 vs 83 | -12.5% | +3.0 | -10 | 0% | -0.10% | n/a |
| \|BTC\| <= 2% | 69 | 57 vs 52 | +5.9% | +1.4 | -8 / -3 / +4 / +11 / +18 | 62% | +2.54% | -1.28% |

- The kill does not trigger. On the 8 jump Fridays the median credit gain is +10% (well above 1%), with a 3.2-point
  volatility pop and 7 of 8 cycles better. 2 of those 8 were weeks the lead actually sold.
- **The jump adds almost nothing.** Every Friday gets a morning premium: credit +8.7% and volatility +1.6 points at 09:45 on
  all days. The diff median is +5 to +7 bp in every bucket: up jumps, down jumps, and quiet days alike. A jump of 5% or more
  happened twice.
- Spread: the median bid-ask / mid by time is 09:35 6.9%, 09:45 5.7%, 10:00 6.3%, 10:30 5.7%, 12:00 5.4%, 15:50 8.0%. 15:50
  is the widest mark of the day, which explains part of the gap whenever the call is sold at the bid.

### Timing sweep, all 102 Fridays (bid)

| time | credit gain, median | diff p10 / p25 / median / p75 / p90 (bp) | hit | sum | sum without best 10 | by year 2024 / 2025 / 2026 (sum) |
|---|---|---|---|---|---|---|
| 09:35 | +11.3% | -9 / +0 / +8 / +14 / +19 | 72% | +3.74% | -0.09% | +0.28 / +5.35 / -1.89% |
| 09:45 | +8.7% | -9 / -1 / +5 / +11 / +18 | 65% | +4.76% | +0.42% | +0.19 / +4.91 / -0.34% |
| 10:00 | +5.6% | -12 / -4 / +3 / +11 / +18 | 61% | +1.78% | -1.10% | +0.18 / +1.08 / +0.51% |
| 10:30 | +10.1% | -9 / -3 / +5 / +12 / +15 | 62% | +4.49% | +0.55% | -0.16 / +1.88 / +2.77% |
| 12:00 | +8.3% | -8 / -1 / +5 / +11 / +17 | 67% | +5.10% | +0.93% | +0.10 / +1.87 / +3.13% |

The 0.68 fill changes each sum by 0.2 points or less.

- The median gain is a steady +3 to +8 bp per cycle at every time. The sum mostly comes from a few cycles: without the best 10
  it is between -1.1% and +0.9%.
- The early marks (09:35, 09:45) won in 2025 and lost in 2026. 12:00 is the steadiest: positive in every year, the best sum
  without the best 10 cycles (+0.93%) and the shallowest p10.
- On the BTC > +3% Fridays, 09:35 is the best mark (median +10 bp, 8 of 8 better). From 10:00 on, the jump edge falls to a
  median of +3 to +7 bp with a 62-75% hit rate. Whatever implied-volatility pop the jump brings is gone by 10:00.

### Spliced into the covered-call lead (main weights w0)

| variant | changed calls (per leg) | changed-call sum vs 15:50 | full CAGR / Sharpe / DD | OOS CAGR / Sharpe | vs the lead: OOS CAGR / Sharpe, without the best 10 days |
|---|---|---|---|---|---|
| lead, 15:50 (comparator) | - | - | 60.9% / 2.68 / -12.4% | 49.3% / 2.34 | - |
| 09:45 when BTC > +3% (the rule) | 2 | +1.50% vs +1.13% | 60.9 / 2.68 / -12.4 | 49.3 / 2.34 | +0.1 / +0.00, +0.0 / +0.00 |
| 09:45 when BTC > +2% | 3 | +1.98% vs +1.51% | 60.9 / 2.68 / -12.4 | 49.3 / 2.34 | +0.1 / +0.00 |
| 09:45 when BTC > +5% | 1 | +0.96% vs +0.64% | 60.9 / 2.68 / -12.4 | 49.3 / 2.34 | +0.0 / +0.00 |
| 09:45 every Friday | 19 | +10.01% vs +8.52% | 61.0 / 2.69 / -12.4 | 49.5 / 2.35 | +0.2 / +0.01, +0.1 / +0.00 |
| 10:00 every Friday | 19 | +10.80% vs +8.52% | 61.0 / 2.69 / -12.4 | 49.6 / 2.36 | +0.4 / +0.02, +0.2 / +0.01 |
| 12:00 every Friday | 19 | +9.24% vs +8.52% | 60.9 / 2.69 / -12.4 | 49.4 / 2.35 | +0.1 / +0.01, +0.1 / +0.00 |

## Verdict

**Idea 22 is not adopted: too few trades.**

- The rule passes its own kill: the median credit gain on BTC > +3% mornings is +10%, 7 of 8 cycles are better, and the
  median cycle is +6 bp.
- But it fires on only 8 Fridays in two years, and on just **2** weeks the lead actually sold. It leaves the stack at
  60.9 / 2.68, identical to the lead.
- The jump is not the driver either. Down-jump and quiet mornings show the same +5 to +7 bp median gain over 15:50.

**Side finding: an execution note for the lead.** Selling the weekly call at any time before the close beats 15:50 by a median
of +3 to +8 bp per cycle. Part of this is that 15:50 has the widest bid-ask spread of the day (8.0% vs 5.4-5.7% at midday). It
is small and concentrated, and OOS only:

- the sum without the best 10 cycles is near zero;
- there are 19 changed calls;
- the splice adds at most +0.4 OOS CAGR / +0.02 Sharpe (10:00), and that time is the weakest in the standalone sweep.

If the covered-call lead goes to paper trading, sell it around midday (12:00 is the steadiest by year), not at 15:50, and
log the fills. This is not a strategy change and does not go in the positive list.
