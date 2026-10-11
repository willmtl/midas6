# Wheel Strategy Backtest — Design

**Date:** 2026-10-11
**Status:** Design approved pending spec review
**Author:** William (via Claude)

## 1. Motivation & intent

Test a short-premium **wheel** strategy (cash-secured put → assignment → covered call → repeat)
as a new book. The user wants all three facets of short-premium harvesting in one engine:

1. **The wheel as an entry mechanism** — sell CSPs to get assigned stock at a discount, then
   sell covered calls against it.
2. **A standalone premium-harvesting book** — collect the volatility risk premium (VRP) as its
   own return stream.
3. **A regime-timed seller** — only sell when IV is rich (implied > realized).

All three are facets of one wheel engine and are tested through a single backtest framework.

### Prior findings this must respect (from project memory)

- **Margin is off the table** ([[return-priority]]) → only *cash-secured* puts and *covered* calls.
  No naked strangles/straddles.
- **Covered calls cap the tail and lost return** when tested frictionlessly on the flagship
  ([[options-on-flagship]]). The wheel is more defensible (full tail while FLAT; owns real shares
  after assignment), but the tail-cap during the covered-call phase is a real cost we must measure.
- **Sell-side VRP edge is real but friction eats it.** Earnings iron condors were gross-positive
  (+4.1%/event, ~68% win every year) but **net-negative every year at retail 4-leg spreads**
  ([[earnings-vol-risk-premium]]). A single-leg wheel pays only ~1 spread per entry/exit (vs 4 for
  a condor), so friction is ~4× smaller — the main reason this could survive where the condor died.
- **`OptionSnapshot.atm_iv` is 30-day IV and understates real moves (~2×).** Price options from
  **real Polygon OPRA contract fills**, not Black-Scholes off `atm_iv`.
- **No index-ETF option data is stored** — SPY/IWM/QQQ are absent from `OptionSnapshot`; Phase 2
  requires a Polygon OPRA backfill.

## 2. Success criteria (two benchmarks, reported together)

The wheel is judged against **both** bars in one backtest; the data decides which framing holds:

- **Benchmark A — beat buy-and-hold of the same underlying** (strict [[return-priority]] bar).
  Does premium collected over the window outweigh capped tails + cash drag during FLAT phases?
- **Benchmark B — standalone equity curve vs SPY** (income-book framing, like the analyst-revision
  and FDA books).

Every study persists to `BacktestResult` + JSON per [[always-save-backtests]]. No throwaway prints.

## 3. Universe (two phases)

| Phase | Universe | Option data | Window |
|---|---|---|---|
| **1 — stocks** | 829-name `OptionSnapshot` universe, filtered to liquid chains | ThetaData `OptionSnapshot` + Polygon OPRA real fills (ready) | 2022-09 → 2026 (~4yr) |
| **2 — ETFs** | SPY / QQQ / IWM | Requires fresh Polygon OPRA backfill | after backfill |

**Liquid-chain filter (as-of-date, no look-ahead):** minimum open interest and maximum bid-ask
spread measured at each trade date on the specific strike/expiry being sold. Names/strikes that
fail the filter on a given date are skipped that date (not survivorship-pruned up front).

Segment all results by cap × sector per [[segment-by-cap-sector]] — never average across the universe.

## 4. Engine: one wheel simulator

Per-underlying state machine:

```
FLAT (cash, short a put)
  └─ at expiry: put ITM?  ── no ──> collect premium, re-sell put (stay FLAT)
                          ── yes ─> [roll? or take assignment]
                                     └─ assigned ──> LONG
LONG (own shares, short a call)
  └─ at expiry: call ITM? ── no ──> collect premium, re-sell call (stay LONG)
                          ── yes ─> [roll? or take assignment]
                                     └─ called away ──> FLAT
```

- Premiums accrue to cash. Dividends counted while LONG.
- **Assignment rule:** assigned iff the short option is ITM at expiry (daily close resolution).
- **Option pricing:** real Polygon OPRA contract day-agg fills (entry = sell at bid-side,
  exit/assignment valued at intrinsic or repriced from real contract close). Never BS-from-atm_iv.

## 5. Swept parameters (not guessed)

| Dimension | Values | Rationale |
|---|---|---|
| Put/call **delta** | {0.10, 0.16, 0.30} | OTM-safe → aggressive |
| **DTE** | {7, 30, 45} days | weekly → classic monthly wheel |
| **Friction** / leg | {5% retail, 2% mid, 1% institutional} | the make-or-break knob that killed condors |
| **Roll vs assign** | {take-assignment, roll-out-and-down} | realism; rolling adds friction legs |
| **Capital allocation** | {equal-weight, concentrated} | tests tail-driven (concentrate) vs breadth-driven (EW) |

## 6. Regime gate (intent #3)

Overlay switch tested as (a) always-on baseline vs (b) IV-rich-gated, to isolate whether regime
timing adds return:

- Gate on **`atm_iv` percentile rank** (per-name trailing percentile) — only sell when current IV
  sits in a rich percentile.
- And/or **implied-minus-trailing-realized-vol spread** — only sell when implied is richer than
  recent realized.

## 7. Outputs

`BacktestResult[wheel_scanner]` + JSON, per swept variant:

- Total return, CAGR, Sharpe, maxDD
- Assignment rate, premium captured, cash-drag %
- **Benchmark A:** return delta vs buy-and-hold the underlying
- **Benchmark B:** equity curve + total return/Sharpe vs SPY
- Segmentation by cap × sector
- **Friction-sensitivity table** (the decisive view — where does net return cross zero?)

## 8. New files

- `backend/wheel_scanner.py` — engine + parameter sweep (dir-mounted under `backend/`, avoids the
  root-mount gotcha).
- `backend/fetch_opra_etf.py` — Phase 2 ETF option backfill (Polygon OPRA → stored contract aggs).

## 9. Resource / ops constraints

- Heavy sweeps must not run concurrently with the nightly stock-study pipeline — prior OOM crashed
  Postgres at ~31GiB ([[stock-sweep-memory-oom]]). Keep job count modest; run detached in
  `rotation-celery-worker-1` (has egress) or `rotation-backend-1`.
- Phase 2 OPRA backfill: Polygon aggs REST coverage ≈ 2022-06+ on our plan; older = HTTP 403.

## 10. Out of scope

- Naked/undefined-risk structures (require margin).
- Index option data beyond SPY/QQQ/IWM.
- Live/production wiring — this is a research backtest first; wiring is a later decision if it clears
  the benchmarks.
