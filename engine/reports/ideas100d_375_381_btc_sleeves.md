# Global ideas 375-381: BTC sleeves inside the main strategy (2026-12-27)

Script: `engine/experiments/ideas100d/n375_381_btc.py` (harness `dh.py` = ideas100c `bh.py` + the n41 scaling helpers).
Raw output: `engine/reports/ideas100d_375_381_raw.txt`. Run in Docker (`deck-stack exec backend`).

**Baseline:** the main strategy (unlevered idle-capital-to-stack mix) at the main weights on the rerun live stack:
60.3 / 2.66 / -12.4 (IS 2020-23 70.5 / 2.93, OOS 2024+ 48.1 / 2.29, without its 10 best days 49.9 / 2.39).

**Weights:** BTC sleeve gated 12%, BTC sleeve (ungated) 18%, BTC capitulation 40%. The idea text says "20%" and "18 -> 24%".
Those are older units. The tests apply the same relative change (x0.5, x4/3) to the main weights.

**Goal test:** CAGR and Sharpe both higher in IS, in OOS, and after dropping each series' own 10 best days.

**Gross capital:** every variant stays at or below 100% (max overlay use 98% at the 376 size-up).

**Timing:** BTC-side signals are calendar-day (UTC close). They are applied as the legs are: shifted 2 calendar days, then
put onto US sessions. Costs are 30 bp per change of a BTC position, as in `btc_legs.parquet`.

## Results (deltas vs baseline: CAGR points / Sharpe)

| idea | rule | changed days / events | full CAGR / Sharpe / DD | IS | OOS | ex-top-10 | diff without its 10 best diff days | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 375 | ungated sleeve x0.5 while BTC > 2.0x 200-day average, back at < 1.6x | 61 trim days, 1 episode (2020-12-28..2021-04-22), 0 OOS | 59.6 / 2.66 / -12.4 | -1.4 / -0.00 | +0.0 / +0.00 | -0.7 / -0.00 | -7.9% | killed |
| 375 | 1.8 / 1.4 | 79 days, 2 episodes (2021: -3.46%, 2024-03: +0.19%) | 59.6 / 2.66 | -1.4 / -0.00 | +0.1 / +0.00 | -0.6 / -0.00 | -8.0% | killed |
| 375 | 2.2 / 1.8 | 57 days, 1 episode | 59.9 / 2.67 | -0.8 / +0.01 | +0.0 / +0.00 | -0.4 / +0.01 | -6.7% | killed |
| 375 | 2.0 / 1.6 on both sleeves | 1 episode | 59.1 / 2.65 | -2.3 / -0.01 | +0.0 / +0.00 | -1.1 / -0.01 | -13.2% | killed |
| 376 | gated sleeve x4/3 while 30-day USDT supply growth > 5% | 242 sized-up days (37 OOS), 16 episodes | 61.2 / 2.65 / -12.6 | +1.6 / -0.01 | -0.0 / -0.01 | +0.4 / -0.01 | +0.3% | killed |
| 376 | thresholds 3% / 8% | 308 / 182 days | 61.1 / 2.64; 60.9 / 2.65 | +1.6 / -0.02; +1.1 / -0.02 | -0.1 / -0.02; -0.0 / -0.00 | +0.4 / -0.02; +0.3 / -0.01 | -0.0%; -0.7% | killed |
| 377 | capitulation DCA: each weekly buy in thirds (now, +5, +10 sessions) | 168 days, 3 episodes | 60.3 / 2.66 / -12.4 | -0.0 / +0.00 | -0.0 / -0.00 | -0.0 / -0.00 | -0.7% | no effect, killed |
| 377b | lump entry 50% at the trigger, in thirds vs lump | 32 days, 3 episodes | 62.7 / 2.62 vs 62.9 / 2.62 | -0.6 / -0.01 | +0.3 / +0.02 | -0.2 / -0.00 | -4.8% | killed (2020 episode -2.5% of equity) |
| 378 | QQQ 200-day gate switches only after 2 consecutive closes | 38 -> 20 gate flips; 4 -> 2 while the sleeve is on; 4 changed days | 60.4 / 2.67 / -12.4 | +0.1 / +0.00 | +0.0 / +0.00 | +0.1 / +0.00 | -0.04% | **formal PASS, fragile** (2 flips) |
| 378 | 3 closes | 9 changed days | 60.4 / 2.66 | +0.1 / +0.00 | +0.1 / +0.00 | +0.1 / +0.00 | -0.2% | formal PASS, fragile |
| 379 | IBIT holding resized only at > 20% drift, 5 bp per IBIT trade, vs daily resize at 5 bp | 1,396 -> 250 IBIT trades | 60.0 / 2.61 vs 59.5 / 2.62 | +0.5 / -0.02 | +0.5 / +0.01 | +0.3 / -0.01 | -0.9% | cost check: drift trades cost ~nothing; band optional |
| 380 | BTC legs traded at the IBIT close (15:50 decision), actual IBIT closes from 2024-01-12 | 916 days | 59.6 / 2.65 / -11.0 | +0.0 / +0.02 | **-1.5 / -0.05** | -0.4 / -0.01 | -18.2% | **realism cut, see below** |
| 381 | ungated sleeve via a 0.80-delta ~1-year IBIT call (Black-Scholes proxy), roll at 60 DTE | 35 call trades, OOS window only | 59.8 / 2.64 | 0 (no IBIT) | -1.1 / -0.06 | -0.6 / -0.03 | -6.9% | killed |

## Notes per idea

### 375: froth trim on the ungated sleeve
- Only one trim episode at 2.0 / 1.6 (2021), with no trim days OOS.
- Trimming in the 2021 top cost 3.3% of equity. BTC kept rising for weeks after crossing 2x, and the sleeve's own trend
  exit already handles the fall.
- Every neighbour loses. Killed.

### 376: stablecoin supply growth as a size-up for the gated sleeve
- The whole gain is IS (2020-21 issuance boom), and Sharpe falls everywhere.
- Random-timing control (20 circular shifts of the same flag):
  - The rule beats all 20 shifts in IS.
  - It beats only 35% of them in OOS (rule -0.03% vs median +0.38%).
- Killed.

### 377: capitulation sleeve in three tranches
- **Rebuild check:** the capitulation leg was rebuilt from NUPL (Coin Metrics MVRV) and Binance daily closes. It matches
  `btc_legs.parquet` (position identical, return correlation 0.998).
- **Main rule:** the live leg is already a weekly 1/52 dollar-cost average, so thirds of each weekly buy change nothing.
- **Lump-entry version:** thirds help 2022 (+1.2% of equity) but cost 2.5% of equity in 2020. That fails the "no episode
  worse by > 2% of equity" rule. Killed.

### 378: gate confirmation for the gated sleeve
- The rebuilt plain gate matches the live gated position on 100% of sessions.
- Confirmation saves 2 of 4 flips that happen while the sleeve is on.
- **Gain:** +0.40% of equity over 7 years, -0.04% without its 10 best difference days.
- **Verdict:** formally passes every split, but on 2 events. Fragile. It is harmless to adopt as an execution rule, but
  it is not an edge.

### 379: BTC drift band
- **Look-ahead fix:** the first run showed a large false gain. The cause was a weekend look-ahead: a US-session position
  applied to the whole weekend span. In the final run, after a weekend or holiday every variant uses the prior session's
  position.
- **Daily resize:** at 5 bp per IBIT trade it costs only -0.07% of equity over the sample vs free resizing. The backtest's
  free daily resize is therefore not a material bias.
- **20% band:** cuts IBIT trades by 82% (1,396 -> 250) with Sharpe within 0.02 (IS -0.02, OOS +0.01). CAGR is +0.5 because
  the position drifts up in trends.
- **Verdict:** adopt the 20% band as an operational convenience if wanted. It is not a performance edge.

### 380: BTC legs in IBIT hours (realism check, flagged)

> **REALISM CUT ON THE BASELINE: about -1.5 OOS CAGR points and -0.05 OOS Sharpe.**

- **What was tested:** the live legs book BTC from UTC close to UTC close. IBIT can only trade at 15:50-16:00 ET on
  weekdays. Each leg was re-timed so that:
  - the position is decided at 15:50 from the latest signal whose UTC close was already known;
  - after a weekend, Friday's position is held through Monday;
  - returns are IBIT close to close (from 2024-01-12) or the BTC 16:00 ET price (before IBIT existed).
- **Result, main strategy:** 59.6 / 2.65 / -11.0. IS +0.0 / +0.02, **OOS -1.5 / -0.05**, ex-top-10 -0.4 / -0.01.
- **The cut has two parts:**
  - IBIT-close returns vs the same positions at the UTC close: OOS -1.3 / -0.04.
  - Holding Friday's position over the weekend costs about 1.4 IS CAGR points (the control "same positions, UTC close"
    is -1.4 / -0.07 IS vs baseline). The IS part of the IBIT version is flat only because the pre-2024 16:00 ET BTC series
    offsets it.
- **Leg alone, OOS CAGR (UTC close -> IBIT closes):**
  - BTC sleeve gated: 17.1% -> 15.8%
  - BTC sleeve: 17.6% -> 16.9%
  - BTC capitulation: 11.3% -> 9.6%
- **Data warning:** the EODHD 5-minute BTC-USD series at 16:00 ET (`eod5m/BTC-USD`) is not reliable. On the 733 IBIT
  sessions its session returns correlate only 0.83 with IBIT, and over that period they sum to +44.7%, against +34.1% for
  IBIT and +32.5% for the UTC close. With that series the OOS cut looks like -7.9 points, which is a data artefact. The
  IBIT-close number (-1.5) is the one to use.
- **Not adopted as a rule.** The main strategy's BTC numbers should be read about 1.5 OOS CAGR points lower when executed
  through IBIT.

### 381: ungated sleeve via an IBIT long-dated call
- **No real fills:** IBIT 15:50 chains on disk reach only 42-60 DTE, and there are no IBIT LEAPS on disk. The call is
  therefore priced by Black-Scholes at the IV of the ~0.80-delta call in the longest listed expiry (median 49%), with
  half that call's bid-ask (median 2.1% of mid) paid per trade.
- **Cost:** extrinsic at entry is a median 9.9% of spot, so a 1-year call costs ~10% a year in time value against the
  stack's return on the freed ~2/3 of capital.
- **Window 2024-11-19..2026-12, main strategy:**

  | variant | CAGR | Sharpe |
  | --- | --- | --- |
  | baseline main | 52.1 | 2.54 |
  | ungated sleeve as IBIT shares | 52.2 | 2.56 |
  | ungated sleeve as the call | 50.4 | 2.45 |

  The call minus shares is -2.4% of equity, negative in both halves of the window.
- **Verdict:** killed. A real LEAPS chain (ThetaData) could only change this if 1-year IV traded far below the 45-DTE IV.
  On the proxy the extrinsic cost loses.

## Verdict
- **No new edge in the BTC sleeves.**
- **378 (2-close gate confirmation):** formally passes but rests on 2 avoided flips. Logged as fragile.
- **Biggest finding, a realism cut (380):** executing the BTC legs at IBIT closes costs about 1.5 OOS CAGR points
  (-0.05 Sharpe). A conservative weekend rule costs about 1.4 IS points.
