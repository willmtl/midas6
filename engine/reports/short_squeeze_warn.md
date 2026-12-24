# Short-squeeze early warning

Script: `engine/experiments/short_squeeze_warn.py`. Output: `short_squeeze_warn.txt`, `short_squeeze_warn_rows.csv` (events + alarms).

## Verdict

**Detectable at a better-than-random rate, but the warning cannot be traded on its own. It also does not work as a risk filter.**
- The ranking works: AUC is 0.80 both in-sample (IS) and out-of-sample (OOS), and the result is unchanged when 2021 is excluded.
- Precision is low: about 1 alarm in 11 to 13 is followed by a ≥50% run. That is about 8× the 1.1% base rate.
- The alarm mostly picks cheap, heavily shorted, beaten-down names. Coefficients: SI/shares +0.50, log price -0.70, breakout -0.42. Short-volume share, fails-to-deliver (FTD), Reg SHO and days to cover (DTC) add about nothing.
- Buying calls on alarms loses (median -70% to -76% of debit).
- Excluding alarmed names does not remove the worst Reg SHO short losses.

## Setup

- **Events:** price ≥ $3; SI/shares ≥ 15% or DTC ≥ 5 at the last report known before the run (SI lagged 8 sessions); close up ≥ 50% within 10 sessions. The event date is the day after the 10-day low.
  - 1555 events in 2019-26 (IS 1019, OOS 536).
  - Sanity checks, all labelled:
    - GME: 2021-01-05
    - AMC: 2021-05-13
    - BBBY: 2022-07-27
- **Population:** high-SI name-days with price ≥ $3. Name-days inside a run or near a split are excluded. IS has 732k name-days (base rate 1.13%), OOS 429k (1.05%).
- **Features at t-1:**
  - SI/shares level and change, DTC
  - FINRA short-volume share, 5-day level and change
  - SEC FTD / shares (new cache `engine/.cache/sec_ftd/`)
  - Nasdaq Reg SHO flag
  - 20-day breakout, 5-day return, relative volume, price
- **Model:** L2 logistic regression fit on IS 2020-23. An alarm fires when the score is at or above the IS quantile, with one alarm per name per 10 sessions.

## Detection (all-IS fit)

| cut | sample | alarms/mo | precision | false alarms/mo | recall | lead (median sessions) |
|---|---|---|---|---|---|---|
| top 0.1% | IS | 2.5 | 11.0% | 2.2 | 1.7% | 4 |
| top 0.1% | OOS | 4.5 | 8.1% | 4.1 | 4.5% | 10 |
| top 0.5% | IS | 10.8 | 9.3% | 9.8 | 7.9% | 6 |
| top 0.5% | OOS | 12.4 | 7.4% | 11.5 | 11.4% | 8 |
| top 2% | IS | 33.4 | 7.2% | 30.9 | 20.3% | 8 |
| top 2% | OOS | 29.4 | 5.7% | 27.7 | 24.3% | 9 |

- **Fit excluding 2021:** almost the same results. At top 0.5%, IS precision is 8.0% and OOS 6.5%; at top 0.1%, OOS precision is 11.4%.
- **Simple rule** (high SI & 3× relative volume & 20-day high): precision 1.3% IS and 1.5% OOS, with about 80-110 false alarms per month. It is useless.
- **By year (top 0.5%):** precision 5-12% every year. 2021 is the weakest year at 6%, so the result does not rest on the meme year.

## (a) Call spread on top-0.1% alarms

Trade: buy the strike nearest spot at the ask, sell the strike nearest 1.3×spot at the bid, 30-60 day expiry. Enter at EOD on d+1, exit at d+11.

| sample | n | median | win | sum ex-top 5% |
|---|---|---|---|---|
| IS spread | 89 | -70.0% | 9% | -6375 |
| OOS spread | 107 | -76.3% | 14% | -7382 |
| IS stock | 118 | -5.6% | 36% | -952 |
| OOS stock | 161 | -2.1% | 43% | -624 |

- The trade loses in every slice, including without the top 5%.
- Option features at the alarm (call/put volume ratio, skew, ATM IV change) do not separate hits from misses. The call/put stage-2 filter has 0% IS precision.

## (b) Risk filter for the Reg SHO short-stock lead

Trade: short the stock for 20 sessions, no borrow cost; 322 trades.

- **Excluding score alarms in [d-5, d]:** no change, because no Reg SHO short ever coincided with an alarm.
- **Excluding high-SI names at d:** removes 13 trades. The median goes from +15.6% to +15.9%, OOS stays at +23.9%, and the count of ≤ -50% losses drops from 14 to 12.
- **Worst losses are not flagged:** EYEN -501%, TJGC -192%, LEDS -189%, APOP -98%, MARA -97%. None was an alarm or a high-SI name.
- The tail risk of that lead comes from low-SI names, so this squeeze model cannot catch it.

## Live

`squeeze_score(date)` uses the IS fit and the top-0.5% cut. Its split window looks backward only. It returns the scored names with an alarm flag.

## Limitations

- **Borrow fee and availability:** no history, and these are likely the strongest real signal.
- **SI denominator:** shares outstanding (EDGAR dei), not float.
- **FINRA short-volume share:** off-exchange volume only.
- **FTD gaps:** the SEC returned 404 for 2019-10a, 2020-02 to 2020-04, and late 2026.
- **Option quotes:** closing EOD, not 15:50.
- **Reg SHO list:** Nasdaq only.
- **Survivorship:** the delisted-name CIK lookup is via Polygon and may miss some.
