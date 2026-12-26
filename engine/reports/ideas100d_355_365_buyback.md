# Ideas 355-365: buyback day trade filters and sizing (2026-12-27)

Source: `engine/reports/new_ideas_2026-12-27.md` (section "buyback day trade"). Frame: the main strategy (unlevered
idle-capital-to-stack mix, overlays x0.5 after VIX/VIX3M > 1.05), baseline 60.3 / 2.66 / -12.4 (IS 2020-23 70.5 / 2.93, OOS 2024+
48.1 / 2.29, without the top 10 days 49.9 / 2.39). No margin, no shorting. The buyback column (big buyback authorization >= 5% of
market cap, market cap >= $1B, buy the open, sell the close) is reweighted per event by a multiplier (0 = skip, 1.5 = size up);
the freed or used capital goes to / comes from the stack. Every rule has a 20-seed random control (same number of events,
same multiplier, random events).

Two samples: the day-trade sample (`buyback_authsize_rows.csv`, 665 events 2016-10 .. 2026-09, open-to-close minus 10 bp; IS
2016-2020 n 178, OOS 2021+ n 487) for the per-trade split, and the 513 events of the main frame (2020+) for the main-strategy run.

Scripts `engine/experiments/ideas100d/n355_365.py`, follow-up `engine/experiments/ideas100d/n365x.py`; raw output
`engine/reports/ideas100d_out/n355_365_raw.txt`.

## Results (deltas IS / OOS / without top 10 days, CAGR / Sharpe, vs baseline)

| idea | rule | events changed | result | control (20-seed median) | verdict |
|---|---|---|---|---|---|
| 355 | 5-session run-up to the filing close >= +8% -> skip | 65 | 62.0 / 2.72; +3.5/+0.10, -0.3/-0.01, +1.3/+0.06; w/o its 10 best days -3.5% | -0.1/-0.00, -0.9/-0.03, -0.5/-0.02 | killed alone (fails OOS); useful in the 365 combination below. Run-up >= 5%: OOS -2.1 |
| 356 | next-open gap > +4% -> skip | 61 | +0.9/+0.03, -2.8/-0.07, -1.1/-0.01 | | killed (big-gap trades are good OOS, +0.92%) |
| 356b | gap <= 0 -> 1.5x | 192 | +0.5/-0.04, +1.2/+0.03, +0.3/-0.02; peak use 109% | +0.2/-0.04, +0.7/-0.02 | killed (Sharpe down IS, needs margin) |
| 357 | first program in 3 years -> 1.5x (renewal skip variant) | 266 / 247 | +2.8/-0.00, -0.0/-0.07, +0.7/-0.04 / renewal skip -4.9 OOS | +0.4/-0.05 | killed: first programs worse OOS than renewals |
| 358 | authorization <= cash and equivalents -> 1.5x | 135 | +2.3/+0.02, +0.5/-0.03, +0.8/-0.01; 104% use | -0.1/-0.03 | killed (OOS Sharpe down). Cash only (no short-term investments tag on disk); frames are latest-filed values, not point-in-time |
| 359 | dividend raise around the filing -> 1.5x | 33 | -0.2/-0.02, -0.3/-0.01, -0.2/-0.01 | | killed: raise trades +1.23% IS but -0.16% OOS (n 32). Raise approximated by ex-dividend amounts (no declaration dates on disk), 135 of 368 tickers have files |
| 360 | 63-session return <= -20% -> 1.5x (and > 0 -> 1.5x) | 37 / 297 | -1.3/-0.06, +0.5/+0.01, -0.4/-0.03 / +0.2/-0.04, +1.0/-0.02 | | killed (IS n 3 for the deep losers; the uptrend variant loses to its control) |
| 361 | size >= 10% of market cap -> 1.5x (5-10% skip variant) | 253 / 260 | +0.0/-0.06, +1.8/+0.02, +0.6/-0.03 / -2.2, -1.2, -1.8 | +1.1/-0.03 | killed |
| 362 | QQQ opens < -1% -> skip (and < -0.5%) | 46 / 114 | +1.1/+0.04, -1.7/-0.07, -0.2/-0.01 / +0.3/+0.02, -0.4/+0.00, -0.0/+0.02 | | killed |
| 363 | 20-day FINRA short-volume ratio top tercile of the name -> 1.5x | 98 | +0.8/+0.01, -0.1/-0.03, +0.4/-0.00; 109% use | | killed (percentile known for 194 of 665) |
| 364 | acceptance after the close (IS-chosen half) -> 1.5x; skip pre-market filings | 245 / 234 | +2.1/-0.01, +1.6/-0.01, +1.2/-0.02 / +0.6/+0.03, -1.4/-0.03, -0.6/+0.00 | +0.8/-0.03 | killed. Per trade, after-close filings are better in both halves (+0.61% / +0.79% vs pre-market +0.31% / +0.20%), but 1.5x sizing lowers Sharpe and skipping pre-market loses OOS CAGR |
| **365** | **sector ETF open gap same sign and >= 50% of the stock's gap -> skip** | **83 (IS 46, OOS 37)** | **61.2 / 2.68 / -12.4; +1.2/+0.03, +0.4/+0.01, +0.8/+0.02; w/o its 10 best days -6.2%** | -1.2/-0.03, -1.5/-0.05, -1.2/-0.04 (1/20 pass) | **positive, flagged concentrated** |
| **365 + 355** | **skip when the sector ETF explains >= 50% of the gap or the 5-session run-up >= 8%** | **137 (IS 73, OOS 64)** | **63.0 / 2.75 / -11.8; +4.5/+0.13, +0.6/+0.02, +2.2/+0.09; w/o its 10 best days -1.7%** | +0.1/+0.01, -1.2/-0.04, -0.9/-0.02 (4/20 pass) | **positive, best version; paper first** |

## 365 gating (follow-up `n365x.py`)

Per trade (day-trade sample, sector gap known for 370 of 665): sector-explained gaps IS n 13 mean -0.90%, OOS n 75 mean +0.00%;
the rest IS n 24 -0.02%, OOS n 247 +0.48%. Skipping a zero-edge trade hands its capital to the stack for the day.

| threshold (share of the stock's gap the ETF gap explains) | events | IS | OOS | without top 10 | w/o its 10 best days |
|---|---|---|---|---|---|
| 30% | 130 | +1.8/+0.05 | +1.6/+0.06 | +1.6/+0.06 | -6.0% |
| 50% (idea) | 83 | +1.2/+0.03 | +0.4/+0.01 | +0.8/+0.02 | -6.2% |
| 70% | 65 | +1.0/+0.02 | +0.7/+0.03 | +0.8/+0.02 | -5.4% |
| 100% | 44 | +0.2/-0.00 | -0.2/-0.01 | -0.0/-0.01 | -5.3% |
| 50%, stock gap up only | 46 | +0.7/+0.02 | +0.4/+0.02 | +0.5/+0.02 | -4.4% |
| 50%, stock gap down only | 37 | +0.5/+0.01 | +0.0/-0.01 | +0.2/+0.01 | -5.5% |

- Neighbours 30% and 70% agree with 50%; 100% is too strict (44 events) and is flat.
- Difference by year (50%): 2020 +2.8%, 2021 -0.3%, 2022 -0.5%, 2023 +0.7%, 2024 +0.7%, 2025 -1.3%, 2026 +1.5%. The 30% version
  is 2020-heavy (+7.6% of its gain in 2020, other years -1.9 .. +1.7%).
- Concentration: the 50% rule's gain is gone without its own 10 best difference days (-6.2%); best days 2020-04-22 +2.11%,
  2020-03-05 +1.23%, 2022-02-03 +1.19%, 2022-03-11 +0.93% (skipped trades that lost on high-beta market days). 152 days differ,
  96 positive. The combination with the run-up skip is less concentrated (-1.7% without its 10 best days, positive in 6 of 7
  years, 2025 -1.9%).

## Notes
- Sector ETF from the SIC code (sec_etf of 339-347); the gap test uses the ETF's open vs prior close on the trade day.
- Unknown features (no bars, no SIC, no filings) keep the trade (multiplier 1).
- 356: `buyback_authsize.md` already splits big vs small by gap; the big-gap trades are the better ones OOS, so the skip fails.
- Positive rows go to `docs/ideas100_positive.md` (365 and 365 + 355), flagged as concentrated; paper-trade before live.
