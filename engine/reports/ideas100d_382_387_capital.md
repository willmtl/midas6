# Global ideas 382-387: capital efficiency without margin (2026-12-27)

Script: `engine/experiments/ideas100d/n382_387_capital.py` (harness `dh.py`). Raw output: `engine/reports/ideas100d_382_387_raw.txt`.
Run in Docker (`deck-stack exec backend`), sections selected with `SEC=`.

**Baseline:** the main strategy (unlevered idle-capital-to-stack mix) at the main weights on the rerun live stack:
60.3 / 2.66 / -12.4 (IS 2020-23 70.5 / 2.93, OOS 2024+ 48.1 / 2.29, without its 10 best days 49.9 / 2.39).

**Overlay use at the main weights:** median 24% of equity, above 50% on 10% of days, above 70% on 2%, above 85% on 0%,
max 98%. Every idea here that "waits for overlays to be busy" therefore has very few days to act on.

**Goal test:** CAGR and Sharpe both higher in IS, in OOS and once each series' own 10 best days are dropped. The tables
also show the difference without the rule's own 10 best difference days. Gross capital stays at or below 100% in every
variant.

## Results (deltas vs baseline: CAGR points / Sharpe)

| idea | rule | events | full CAGR / Sharpe / DD | IS | OOS | ex-top-10 | diff without its 10 best diff days | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 382 | spreads + calendars at full size until overlays use > 85%; wheel cut by 4% of the extra size (mid fills, as the stack books them) | 1,713 days | 64.0 / 2.73 / -12.4 | +3.6 / +0.09 | +3.6 / +0.05 | +3.3 / +0.08 | +8.6% | PASS at mid fills only |
| 382 | same, calendars at half-spread fills | | 62.6 / 2.69 / -12.5 | +2.0 / +0.04 | +2.6 / +0.01 | +2.1 / +0.03 | +3.2% | PASS, thin OOS Sharpe |
| 382 | same, calendars at natural fills | | 61.3 / 2.64 / -12.6 | +0.5 / -0.01 | +1.6 / -0.03 | +0.8 / -0.02 | -2.2% | fail |
| 382 | 70% threshold, half-spread fills | | 62.3 / 2.68 | +1.9 / +0.04 | +2.1 / -0.01 | +1.8 / +0.02 | +2.6% | fail (OOS Sharpe) |
| 382 | control: wheel cut only | 1,555 days | 59.9 / 2.66 | -0.6 / -0.01 | -0.2 / -0.00 | -0.4 / -0.01 | -2.3% | the cut alone loses |
| 383 | 0.20 / 0.05 put credit spread instead of the cash-secured put on Fridays with overlay use > 50%, wheel flat, max loss = the put's capital (half-spread fills) | 23 weeks | 59.2 / 2.47 / -15.6 | -0.2 / -0.23 | -2.2 / -0.16 | -1.1 / -0.20 | -18.1% | killed |
| 383 | overlay use > 30% | 63 weeks | 60.2 / 2.24 / -17.5 | +3.2 / -0.47 | -3.9 / -0.37 | -0.5 / -0.42 | -20.9% | killed |
| 383 | every Friday with the wheel flat | 177 weeks | 45.4 / 1.19 / -62.4 | -12.6 / -1.57 | -17.3 / -1.34 | -15.0 / -1.41 | -69.2% | killed |
| 384 | shares-leg trades through a 0.80-delta ~60 DTE call, only when its bid-ask < 2% of mid; freed capital to the stack | 12 of 126 trades | 60.7 / 2.67 / -12.8 (delta-matched) | -0.0 / -0.01 | +0.8 / +0.02 | +0.3 / +0.01 | -3.8% | fail (too few liquid calls) |
| 384 | bid-ask < 5%, one call per share, freed capital to the stack | 59 trades (IS 44, OOS 15) | 62.1 / 2.68 / -12.7 | +1.3 / +0.00 | +2.3 / +0.05 | +1.2 / +0.01 | -6.9% | formal PASS, **fragile** |
| 384 | bid-ask < 5%, delta-matched calls (1/delta per share), freed capital to the stack | 59 trades | 62.8 / 2.70 / -12.8 | +2.2 / +0.02 | +2.8 / +0.06 | +1.7 / +0.03 | -4.9% | formal PASS, **fragile** |
| 384 | bid-ask < 5%, delta-matched, no capital freed (control) | 59 trades | 60.9 / 2.67 / -12.5 | +0.0 / -0.01 | +1.1 / +0.04 | +0.3 / +0.01 | -9.9% | fail |
| 385 | buyback day trade through the 0.80-delta nearest-week call (09:35 ask -> 15:50 bid) | 0 events with bid-ask < 5%; 190 with any | 42.5 / 1.96 / -15.2 (any bid-ask) | -18.8 / -0.67 | -16.6 / -0.75 | -16.7 / -0.74 | -83.8% | killed |
| 386 | 0.30-delta weekly covered calls on open shares-leg trades, Fridays with overlay use > 70% | 58 calls | 59.6 / 2.64 / -12.4 | -0.9 / -0.02 | -0.6 / -0.03 | -0.7 / -0.02 | -3.8% | killed |
| 386 | overlay use > 50% / always | 89 / 146 calls | 59.4 / 2.64; 59.1 / 2.63 | -1.2 / -0.02; -1.7 / -0.04 | -0.6 / -0.03; -0.7 / -0.03 | -0.8; -1.0 | -5.0%; -6.7% | killed |
| 387 | realism: no bills on cash released by an overlay sale on its settlement day | 334 days | 60.2 / 2.66 / -12.4 | -0.1 / -0.00 | -0.3 / -0.01 | -0.2 / -0.01 | -0.8% | realism cut, tiny |

## Notes per idea

### 382: funding order (spreads and calendars first, wheel last)
- **Split of the stack's return (excess over bills):**
  - wheel part: 21.6% CAGR, Sharpe 1.49 (IS 1.75, OOS 1.08)
  - spreads + calendars part: 15.4% CAGR, Sharpe 1.63 (IS 1.46, OOS 1.82)
- **The rule:** keep the spreads + calendars part at full size (as if the stack held 100% of equity) until overlays use
  more than 85%. The extra debit is paid by cutting the wheel's cash-secured puts by 4% of the extra size. Extra size
  averages 0.24 (max 0.84).
- **At mid fills:** +3.6 CAGR in both IS and OOS, Sharpe +0.09 / +0.05, +8.6% of equity without its 10 best difference
  days. Every year but 2021 is positive (2021: -1.5% of equity).
- **The fill problem:** the stack books its calendars at mid (daily mid marks, 1% of equity per weekly cycle). The earlier
  check `stack_cal_fill.md` found:
  - calendars lose at natural fills;
  - at half-spread they keep under half of their mid gain (3.8 of 6.9 CAGR points lost);
  - real prints fill at about 0.68 of the spread (memory note).

  Charging that drag on the extra size only:

  | fills | IS | OOS | ex-top-10 | verdict |
  | --- | --- | --- | --- | --- |
  | half-spread | +2.0 / +0.04 | +2.6 / +0.01 | +2.1 / +0.03 | still passes, OOS Sharpe gain is +0.01 |
  | natural | +0.5 / -0.01 | +1.6 / -0.03 | +0.8 / -0.02 | fails |

  The put spread is also booked at mid. It got no haircut, so even these numbers are generous.
- **Verdict: fill-dependent, fragile.** The rule scales up the part of the stack whose fill quality is unproven.
  - Adopt only if the IBKR combo paper test (see the calendar paper-trade note) shows calendar fills near half the spread
    or better.
  - At about 0.68 of the spread, the gain is roughly zero.

### 383: put credit spread on overlay-heavy weeks (killed)
- **Sizing:** "max loss = the put's capital" means about 28 spreads per cash-secured put (median width 3.5% of spot).
  That is hidden leverage. One bad week loses 14-18% of equity at the 50% / 30% thresholds, and 41% when used every week.
- **Results:** OOS Sharpe falls by 0.16-1.3 in every variant. Killed.
- **Not tested:** a risk-equal version (same contract count, long 0.05 put as a hedge). It frees cash that has nowhere to
  go on those days and pays for the hedge. Not worth testing.

### 384: shares-leg trades through deep calls (formal pass, fragile)
- **Liquidity:** single-name 0.80-delta 40-90 DTE calls (15:50 chain) are wide. The median entry bid-ask is 4.4% of mid,
  and only 11% of trades are under 2%. With the 2% limit only 12 of 126 trades qualify, and the rule fails.
- **With a 5% limit (59 trades: 44 IS, 15 OOS), bought at the ask, sold at the bid:**
  - one call per share: per trade +7.2% vs shares +7.8%;
  - delta-matched (1/delta calls): per trade +9.0%;
  - extrinsic at the ask: 3.3% of spot.
- **Where the gain comes from:** the call costs about 18-22% of the stock, so about 80% of the slot's capital moves to the
  stack. The pass comes from that freed capital. The same calls with no capital freed fail IS.
- **Why it is fragile:**
  - It is embedded leverage: full delta exposure on about 20% of the cash.
  - Without the rule's own 10 best difference days the gain is -4.9% of equity. The pass rests on a few crash days where
    the call's convexity capped the loss (by year: 2022 +7 and 2025 +10 points, the other years flat).
  - It needs a liquidity filter that keeps under half the trades.
- **Verdict:** formal PASS, flagged fragile (few days carry it, 15 OOS trades).

### 385: buyback day trade through calls (killed)
- **Coverage:** of the 665 buyback events, 197 have both a 09:35 and a 15:50 quote in `chain5m` (nearest weekly expiry,
  median 8 DTE).
- **Liquidity:** the 0.80-delta call's 09:35 bid-ask is a median 25.9% of mid, and no event is under 5%.
- **Cost of paying the spread:** ask to bid gives -2.6% per event, against +0.45% net for the shares (mid to mid +0.2%).
  The whole edge is eaten many times over. Killed.

### 386: weekly covered calls on open shares-leg trades (killed)
- **Result:** selling 0.30-delta weekly calls caps the pullback rebound that the trade exists for. Per call -1.6% of spot
  mean (-1.1% median) at the 70% threshold. All thresholds lose in IS, OOS and ex-top-10. Killed.

### 387: settlement-day bills (realism check)
> **REALISM CUT ON THE BASELINE: about -0.1 IS / -0.3 OOS CAGR points, -0.01 OOS Sharpe.**

- **What was tested:** no bill interest on cash released by an overlay sale until it settles (T+1).
- **Size:** released cash averages 3.9% of equity per day, so the lost bills are about 0.8% of equity over the whole
  sample.
- **Verdict:** negligible, not a rule. Read the baseline as about 0.3 OOS CAGR points lower.

## Verdict
- **No clean new edge in capital efficiency without margin.**
- **382 (funding order):** passes at mid and half-spread fills (+2.0 / +2.6 CAGR at half-spread) but fails at natural
  fills. Logged as fill-dependent and fragile. It needs the combo-fill paper test before any use.
- **384 (deep calls on the shares leg, 5% bid-ask limit, freed capital to the stack):** formally passes (OOS +2.8 /
  +0.06) but is embedded leverage carried by a few crash days. Logged as fragile.
- **383, 385 and 386:** killed.
- **387:** a negligible realism cut (-0.3 OOS CAGR points).
