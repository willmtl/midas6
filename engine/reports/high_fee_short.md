# High IBKR borrow fee (>= 100%) as a short signal: refuted (2026-12-25)

Backlog question: does an IBKR fee >= 100% (shortable) predict 20-session underperformance on any >= $10 name, i.e. is the fee itself the signal?
Script `engine/experiments/high_fee_short.py`; mix check `backend/sharpe3_round44b.py` with `SETS=hifee` (`KINDS=long-SPY-short` for the reverse).

## Setup
- IBorrowDesk 2015-07..2026-12: a ticker's fee crosses >= 100% (previous row < 100%) with shares available; one event per ticker per 90 days: 14,031 crossings.
- Short at the first open after the fee date if open >= $10 and 20-day median dollar volume >= $1M; 20 sessions; real fee of each held day /360 on the marked notional; 25 bp a side. 807 trades (IS <= 2022: 398, OOS 2023+: 409). Reg SHO names not excluded.
- Sleeve scaled to 10% IS vol and added to the turbulence-gated four-signal portfolio + .5 earnings yield (reference, corrected 2026-12-25 for the `core_candle` calendar bug: IS 3.17 / OOS 2.82 / no-10-best 2.41; raw short best weight w .1: 3.14 / 2.68 / 2.27, fixed w .3: OOS 2.36).

## Results (per-trade % of entry notional)
| side | median | mean | win | worst 5% | best 5% | sleeve Sharpe IS / OOS | mix at w .3: IS / OOS / no-10-best |
|---|---|---|---|---|---|---|---|
| short, raw | -6.9 | -5.8 | 29% | -35.2 | +36.0 | -1.07 / -1.99 | 3.16 / 2.79 / 2.38 |
| short, SPY-hedged | -5.7 | -4.7 | 31% | -34.6 | +36.5 | -0.96 / -1.44 | 3.15 / 2.79 / 2.38 |
| reverse: long stock, short SPY, no fee | -2.2 | -3.7 | 35% | -45.0 | +23.5 | -2.23 / -0.86 | below reference |

Dropping the 10 best or best 5% trades makes the short worse (OOS sleeve -2.76 / -3.69); every mix weight lowers the reference OOS and no-10-best.

## Verdict
Refuted. High-fee stocks do lag SPY over 20 sessions (the long side loses a median 2.2% after costs), but a >= 100%/yr fee costs ~8% over the hold, so the borrow market prices the underperformance and more. The fee is not a tradable signal on its own; the round-44 stock-offering short works only because its event (dilution) moves price beyond the fee.
