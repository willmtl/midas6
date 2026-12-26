# Ideas 405-414: execution, cost and tax (2026-12-27)

Source: global ideas 405-414 of `engine/reports/new_ideas_2026-12-27.md`. Scripts:
`engine/experiments/ideas100d/n405_414_exec.py` (sections chosen by the SEC env var: 405-409, 412-414) and
`engine/experiments/ideas100d/n411_assign_open.py` (411). Raw output: `engine/reports/ideas100d_405_414_raw.txt`.

Baseline = main weights on the rerun live stack (shares leg 72%, buyback 22%, bull call 4%, BTC sleeves; idle capital to the
stack, resized daily at 2 bp per unit): full 60.3% CAGR / Sharpe 2.66 / max drawdown -12.4%; IS (to 2023) 70.5 / 2.93; OOS
(2024+) 48.1 / 2.29; without the 10 best days 49.9 / 2.39. Deltas below are CAGR points / Sharpe.

## Verdicts

| # | Idea | Result | Verdict |
|---|---|---|---|
| 405 | No-trade band on the daily stack resize | 5-15% bands: IS +0.0, OOS -0.1 to -0.2; 30% band: IS +0.2 / +0.05, OOS -0.0 / +0.08, but -5.9% without its 10 best difference days | refuted (the 30% band is de-risking, not an edge) |
| 405b | Whole QQQ contracts (realism) | $250k: IS -4.1 / -0.07, OOS -5.2 / -0.06; $1M: IS -2.9, OOS -3.0 | **REALISM CUT for small accounts** |
| 406 | Stack sized on Friday only | IS -6.4 / -0.03, OOS -8.6 / -0.27; shrink daily + grow weekly: IS -0.8, OOS -2.6 | refuted (confirms mix_resize.md) |
| 407 | Shares-leg entry at 15:50 of the pullback day, not the next open | IS -0.3 / -0.02, OOS -0.0 / -0.00, ex-top10 -0.2 / -0.01 | refuted |
| 408 | Buyback day trade filtered or costed by estimated spread | skip > 20 bp: IS -1.6 / -0.04, OOS +0.3 / +0.04; own-spread cost: IS -8.8 / -0.28 | refuted (estimator too noisy; see caveat) |
| 409 | Canadian tax-loss sale of losing shares-leg trades in late December | no trade qualifies (5 trades span a year end, none down > 5%) | no-op |
| 410 | Section 1256 index options (XSP/SPX) for the stack's put spreads | not run | not relevant: US tax rule, user is a Canadian resident (spy_xsp_tax.md: fills, not tax, decide) |
| 411 | Sell assigned wheel shares at 09:35 on the next session | vs live rule, 21 sessions: IS -1.64, OOS -0.23 points per event; with puts resold: IS -0.78, OOS -0.01 | refuted |
| 412 | BTC legs in IBIT at 15:50 instead of the closing auction | 15:50 cheaper by 3.4 bp size-weighted (n 57, noise 13 bp) = +0.14 points a year | no change needed (noise-sized) |
| 413 | Stack calendars filled at 0.68 of the spread, not mid | IS -2.4 / -0.08, OOS -5.5 / -0.24, ex-top10 -3.7 / -0.16 | **REALISM CUT, Sharpe -0.24 OOS** |
| 414 | Doubled costs on VIX/VIX3M > 1.05 gate days | IS -0.1 / -0.00, OOS -0.1 / -0.00 (45 gate days) | robust (negligible) |

No positives. Two realism cuts to flag: calendar fills (413) and whole-contract sizing for small accounts (405b).

## 405: no-trade band on the daily stack resize

The stack's size is the capital the overlays leave free, so it changes on 699 days (103 a year). A band lets the stack grow only when
the target exceeds the held size by more than the band; shrinks are always made (gross stays at or under 100%).
- 5-15% bands: tickets fall only to 94-98 a year. At 2 bp per unit: IS +0.0, OOS -0.1 to -0.2, Sharpe about 0.
- With a 0.5 bp ticket fee every band loses about 0.8 points (daily resize too: -0.9 IS / -0.7 OOS). At 5 bp per unit: about -1.7.
- 30% band: 67 tickets a year (-35%). 60.4 / 2.73 / -10.4%; IS +0.2 / +0.05, OOS -0.0 / +0.08, ex-top10 +0.1 / +0.07.
  - The gain comes from holding a smaller stack on average (lower drawdown), not from saved costs.
  - Without the rule's 10 best difference days: -5.93%. OOS CAGR is flat. It fails the goal (CAGR must rise in IS, OOS and
    ex-top10).
  - With the 0.5 bp ticket fee: IS -0.5 / +0.03.

Whole contracts (405b). The stack is sized in QQQ option contracts, so at small accounts the held size is rounded down (never above
the target). Costs are charged only when the contract count changes.
- $250k account (3.3-14.8 contracts for a full stack): the held stack averages 89% of the target. 55.7 / 2.60; IS -4.1 / -0.07,
  OOS -5.2 / -0.06, ex-top10 -4.2 / -0.07. **Realism cut of about 4-5 CAGR points at this account size.**
- $1M account (13-59 contracts): 57.4 / 2.58; IS -2.9 / -0.08, OOS -3.0 / -0.08.
- Adding a 15% band changes nothing (IS -5.6 at $250k).
- Control (same band, fractional size): IS +0.0, OOS -0.2.

Verdict: refuted. Daily resize stays. Flag: the backtest assumes fractional sizing; a $250k account should expect about -4 points.

## 406: stack sized on Friday only

The Friday target is held for the week. When the overlays need more cash than is left, they are cut pro rata.
- Overlays are cut on 23% of days, by 48% on those days. 32 changes a year.
- Result: 52.9 / 2.53; IS -6.4 / -0.03, OOS -8.6 / -0.27, ex-top10 -6.6 / -0.14.
- Variant (shrink any day, grow only on the weekly roll): 74 changes a year; IS -0.8 / +0.02, OOS -2.6 / -0.06.

Verdict: refuted. This confirms mix_resize.md: daily resize is needed.

## 407: shares-leg entry at 15:50 of the pullback day

Buy at the 15:50 price on the pullback day (close of the 15:45 Polygon 5-minute bar) instead of at the next open.
- 121 of 126 taken trades have a 15:50 price.
- Next open vs 15:50: mean -0.15%, median -0.01%. The 15:50 buy is dearer on average.
- The 10 largest gains from buying at 15:50 are +2.1% to +4.6%. Without them, the mean is -0.48%.
- On 62 of 121 days the 15:50 price is above the close, so the close-based trigger may not yet hold at 15:50.
- Result: 60.2 / 2.65; IS -0.3 / -0.02, OOS -0.0 / -0.00, ex-top10 -0.2 / -0.01.

Verdict: refuted. Keep the next-open entry.

## 408: buyback day trade by estimated spread

No stock quote history is on disk, so the spread is estimated with Abdi-Ranaldo (close, high and low) over the 21 sessions before
the filing. 509 of 513 events have an estimate: median 29 bp, p75 91 bp, p90 145 bp.

| bucket | n (IS / OOS) | mean | IS | OOS |
|---|---|---|---|---|
| up to 10 bp | 238 (115 / 123) | +0.47% | +0.27% | +0.66% |
| 10-20 bp | 3 | -0.05% | | |
| 20-50 bp | 53 (21 / 32) | +0.44% | -0.03% | +0.74% |
| over 50 bp | 215 (103 / 112) | +0.21% | +0.42% | +0.02% |

- Skip over 20 bp (241 events kept): IS -1.6 / -0.04, OOS +0.3 / +0.04, ex-top10 -1.0 / -0.01. -18% without its 10 best
  difference days.
- Skip over 50 bp: the same.
- Each name's own estimate as its cost (minimum 10 bp): 51.5 / 2.34; IS -8.8 / -0.28, OOS -8.8 / -0.39.

Verdict: refuted. The wide-spread bucket made money in IS and lost its edge OOS, so the filters flip sign between the halves.
Caveat: the daily-bar estimator is noisy and biased upward (the median of 29 bp is well above typical quoted spreads for $5B
names; most estimates are either about 0 or over 50 bp). The own-cost row is therefore an upper bound, not a realism cut. Real
spreads need quote data (not on disk).

## 409: Canadian tax-loss sale

Rule: in the 5th-last session of each year, sell shares-leg trades that are down more than 5%.
- Across the whole sample only 5 taken trades are open across a year end. Their returns at that point are -1.4%, -0.9%, +4.6%,
  +8.6% and +9.0%, so none qualifies.
- The shares leg holds trades for at most 21 sessions and often exits at +20%, so it rarely carries a loss into January.

Verdict: no-op. There is nothing to harvest.

## 410: Section 1256 index options

Not run. The 60/40 treatment is a US tax rule, and the user is a Canadian resident. spy_xsp_tax.md already found that fills, not
tax, decide SPY vs XSP. Marked not relevant.

## 411: sell assigned wheel shares at 09:35

This reuses the replay in `ttt_22_assignment_recovery.py`: 46 QQQ wheel assignments (IS 28, OOS 18), 0.20-delta puts of about 7
days at the 16:15 bid. The replay matches the original on the "hold" and "live" policies (difference 1e-16).
- New policies:
  - Open sale: sell the shares at 09:35 on the first session after assignment (09:30 bar close, 1 bp cost) and hold the cash.
  - Open sale + puts: the same, then sell 0.20-delta puts again.
  - Live + puts (the fair control): the live rule, then puts again once called away.
- Assignments are not all on Fridays (16 Friday, 14 Monday, the rest midweek). The Friday close to Monday open gap is taken in every
  policy, since the assignment is known only after the close.
- First session: close to 09:35 averages +0.25%; 09:35 to the close +0.19% (median +0.16%).

Per event, % of 100 x strike:

| policy | 21 sessions mean | 10% tail | 63 sessions mean | 10% tail |
|---|---|---|---|---|
| hold (no calls) | -0.84 | -11.77 | +2.02 | -10.95 |
| live weak-day call | -0.69 | -6.48 | +1.91 | -5.51 |
| open sale, cash | -1.78 | -4.23 | -1.78 | -4.23 |
| open sale + puts | -1.46 | -6.04 | -0.73 | -5.54 |
| live + puts | -0.97 | -8.80 | +2.67 | -7.63 |

Paired differences at 21 sessions:
- Open sale minus live: mean -1.09, median -0.18; IS -1.64, OOS -0.23; win rate 48%; without the 5 best -1.97.
- Open sale + puts minus live + puts: mean -0.48, median -0.26; IS -0.78, OOS -0.01; win rate 48%; without the 5 best -1.51.

At 63 sessions the gap widens, because the open sale gives up the rebound:
- Open sale minus live: mean -3.69 (IS -5.34, OOS -1.13).
- Open sale + puts minus live + puts: mean -3.40, median -2.88; IS -3.40, OOS -3.42; win rate 28%.

Verdict: refuted. Selling at the open trims the left tail but gives up the rebound and the call premium. The live weak-day
covered call stays.

## 412: IBIT at 15:50 vs the closing auction

57 BTC position-change days fall since IBIT listed (of 153 in total).
- The 15:50 price vs the close, signed so that + means 15:50 is worse: mean -3.9 bp, median -2.6 bp, size-weighted -3.4 bp.
- Noise is large: the mean absolute gap is 13.4 bp and the p90 33 bp.
- By year: 2024 -3.0 bp, 2025 -5.3 bp, 2026 -3.6 bp.
- Effect: +0.14 CAGR points a year in favour of 15:50, less about 1 bp of half-spread.

Verdict: no change needed. Either execution works; the difference is noise-sized.

## 413: stack calendars filled at 0.68 of the spread (REALISM CUT)

The calendar fill drag comes from `stack_cal_fill.csv` (live sizes, fills at 0.5 and 1.0 of the spread, interpolated to 0.68). It is
scaled to the rerun stack as in the bh.py stack swap.

| calendar fill | full | IS | OOS | ex-top10 | stack-alone drag |
|---|---|---|---|---|---|
| 0.50 of the spread | 57.5 / 2.56 | -1.8 / -0.06 | -4.1 / -0.18 | -2.7 / -0.11 | -2.6 pts/yr |
| 0.68 (measured from prints) | 56.4 / 2.51 | -2.4 / -0.08 | -5.5 / -0.24 | -3.7 / -0.16 | -3.6 pts/yr |
| 1.00 (full spread) | 54.6 / 2.44 | -3.6 / -0.12 | -8.1 / -0.37 | -5.4 / -0.23 | -5.3 pts/yr |

**Flag: at the measured 0.68 fill the main loses about 2.4 CAGR points IS and 5.5 OOS, and OOS Sharpe falls 0.24 (more than the 0.1
the idea set as the refit trigger).** The calendar sits inside the stack, so its weight can't be refit in this harness. The earlier
stack_cal_fill report found the calendar breaks even at about 0.8-0.9 of the spread. The IBKR combo paper test (memory: needs fills
near 0.5) decides it.

## 414: doubled costs on gate days

There are 45 VIX/VIX3M > 1.05 gate days (25 IS, 20 OOS).
- Doubling each cost on gate days, one at a time (stack resize 2 bp, buyback 10 bp, BTC legs 30 bp, shares leg 5 bp per side, the
  stack's Friday put sale 3.4 bp): each 0.0.
- All of them at once: 60.2 / 2.66; IS -0.1, OOS -0.1.
- Upper bound, all costs doubled on every day: 54.0 / 2.43; IS -6.3 / -0.21, OOS -6.3 / -0.27.

Verdict: robust to wider spreads on gate days. The main's cost sensitivity sits in normal days (see idea 421).

## Caveats

- 405b assumes one QQQ contract per 100 shares of notional for the stack's put spreads and calendars. The real stack mixes
  strikes, so rounding may be coarser.
- 411 uses the 16:15 EOD chain for consistency with ttt_22 (no chain_1550 replay of the assignment cycle). Cash earns 0 in every
  policy.
- 412 uses the 15:45 5-minute bar close; it is not an auction print.
