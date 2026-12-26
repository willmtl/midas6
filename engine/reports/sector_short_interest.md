# Sector short interest (FINRA, market-cap weighted) — no buy edge

Script: `engine/experiments/sector_short_interest.py`, raw output `sector_short_interest.txt`, daily rows `sector_short_interest_rows.csv`.

## Setup
- Per sector: % shorted = sum(short shares x previous close) / sum(market cap) over liquid names (close >= $5, 20-session
  dollar volume >= $5M, previous session; market cap 50M-5T from SEC dei shares outstanding usable 10 days after its date; names with more than 100% shorted dropped).
- Short interest = FINRA consolidated short interest, 216 settlement dates 2017-12 .. 2026-12, usable 8 business days after settlement.
- Sector = SEC SIC code bucketed by the EDGES map (as market_borrow_stress_sector), traded via the sector SPDRs.
- z-score window 252 days, so z is valid 2018-07-03 .. 2026-12-24. In-sample (IS) <= 2023, out-of-sample (OOS) 2024+.
- Liquid names per sector (median per day): tech 294, financials 313, energy 77, health 411, industrials 220, discretionary 282,
  staples 94, materials 175, utilities 96, real estate 147, communication 32.
- Test 1: sector z above its IS 80th percentile and sector ETF past-20 return below its IS 33rd percentile -> buy the ETF at the next open, hold 20 sessions, no overlapping trades, 2 bp a side; also the low-z side. Compared with dip alone and with the whole-market % shorted z. 300-draw circular-shift placebo.
- Test 2: at each month end, hold the 3 sector SPDRs whose % shorted rose most (or fell most) over 21 sessions; entry next open, exit next month's entry open; turnover costs 2 bp a side. Compared with an equal-weight basket of all available sectors. Placebo: circular shift of the monthly signal, 300 draws.

## Results: own-sector z high + dip, hold 20 sessions (medians in %)
| | n | median | ex-top-5% median | IS | OOS (n) |
|---|---|---|---|---|---|
| pooled dip alone | 615 | +1.48 | +1.13 | +1.42 | +1.56 (220) |
| pooled own-sector z high + dip | 239 | +1.48 | +1.27 | +1.71 | +1.31 (129) |
| pooled whole-market z high + dip | 297 | +1.11 | +0.83 | +0.83 | +1.27 (194) |
| pooled own-sector z low + dip | 141 | +0.91 | +0.21 | +0.60 | +2.33 (27) |
| pooled whole-market z low + dip | 155 (75 dates) | +2.29 | +2.22 | +2.29 | +2.42 (12) |

Per sector, own-sector z high + dip:
| sector | n | median | IS | OOS (n) | placebo >= real | dip alone |
|---|---|---|---|---|---|---|
| industrials XLI | 16 | +4.56 | +6.26 | +2.75 (8) | 0.3% | +0.27 |
| energy XLE | 10 | +4.71 | -0.25 | +5.73 (4) | 2.0% | +2.19 |
| communication XLC | 12 | +4.14 | +4.41 | -0.47 (3) | 12.3% | +2.19 |
| tech XLK | 26 | -1.99 | +0.50 | -2.42 (15) | 100% | +1.82 |
| others (XLF XLV XLY XLP XLB XLU XLRE) | 16-31 | -0.1 .. +2.3 | | | 30-81% | |

## Results: monthly rotation (99 months, median monthly excess vs equal-weight basket)
| hold 3 sectors whose % shorted | excess median | ex-top-5% | IS (65) | OOS (34) | months beating | cumulative vs equal weight | placebo >= real |
|---|---|---|---|---|---|---|---|
| rose most (short build-up) | +0.17 | +0.02 | +0.17 | +0.08 | 54% | +164% vs +65% | 19% |
| fell most (short covering) | -0.70 | -0.79 | -0.66 | -0.93 | 33% | -15% vs +65% | 100% |

## Verdict
- Test 1, own-sector short interest high + dip: pooled it adds nothing over dip alone (+1.48 vs +1.48 median). Of 22 per-sector tests, 2 pass the placebo at 5%: industrials (n 16, holds in IS and OOS) and energy (n 10, all of it OOS). With 22 tests, about 1 is expected to pass by chance. Tech flips negative (OOS -2.42).
- The whole-market z does not beat own-sector. Whole-market low z + dip looks best (+2.29), but it comes from 75 distinct dates and is 92% in-sample (low short interest in 2018-2021 = bull regime). OOS n is only 12.
- Test 2, rotation: buying the sectors with short covering (% shorted fell most) loses steadily: -0.70%/month median, beats the basket in 33% of months, placebo 100%, and it is negative in both IS and OOS. Buying the sectors with short build-up has a typical-month edge near zero (+0.17 median, +0.02 ex-top-5%, placebo 19%). Its +164% cumulative must come from a few big months, since the median is flat (not split out by month; energy is its most-picked sector at 44%). So it is not a buy signal. The usable result is negative: short covering in a sector is a reason to avoid it, not a reason to rotate into it.
- Nothing to paper-trade. Industrials alone (short interest high + dip on XLI) could be re-checked once OOS n reaches 15 or more.

## Caveats
- Tickers map to today's SEC CIK/SIC, so a reused ticker can land in the wrong sector. Sectors come from SIC, not GICS, so they only roughly match the SPDR holdings (communication has only 32 names; Alphabet and Meta sit in tech by SIC).
- The share counts are stale between filings, and names with more than 100% shorted are dropped.
- The rotation's 1-month change mixes changes in sector membership (names entering or leaving the liquid universe) with real changes in short interest.
- Short interest changes only twice a month, so the 252-day z moves in steps and nearby entries are correlated.
