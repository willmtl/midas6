# New ideas 41-45 and 51: Deribit options-flow signals for the BTC sleeve (2026-12-26)

Script: `engine/experiments/ideas100b/n41_45_51_deribit.py` (harness `mixh.py` + `xh.py`). Raw output: `ideas100b_41_45_51_deribit.txt`.
Baseline = MAIN (unlevered idle-capital-to-stack mix): 67.3% / 2.97 / -12.5%, IS 77.4 / 3.10, OOS 55.3 / 2.80, ex best 10 days 55.0 / 2.71.

Data: Deribit option trade prints `engine/.cache/deribit/options_trades/btc_opt_trades_0800_*.parquet`
(642,001 prints, 765 days, 2024-11-21..2026-12-25, 08:00-09:00 UTC window only) and new daily DVOL
`engine/.cache/deribit/dvol_btc_1d_20261226.parquet` (2021-03-24..2026-12-26; trade-tape 30d ATM IV vs DVOL corr 0.95).
The trade tape is OOS only, so tape-based ideas are split into halves H1 < 2025-12-01 <= H2 and signals use trailing ranks only.

| # | idea | verdict | key numbers |
|---|------|---------|-------------|
| 41 | put/call volume ratio | REFUTED | BTC 5d fwd in the put-heavy tercile: H1 median +73 bp, H2 -84 bp (sign flips). Gate off in top tercile: 67.2 / 2.97, OOS 54.9 / 2.79, ex top 10 days 54.9; off in bottom tercile: 66.6 / 2.96, OOS 53.6 / 2.76. 2 gates tried |
| 42 | block call buys (>= 50 BTC, also >= 200 BTC) | REFUTED | 1,103 block prints on 384/765 days. 7d fwd on vs off: H1 10.6 vs 8.0 bp, H2 -70.5 vs -64.3 bp; >= 200 BTC: H1 -91 vs +23, H2 -59 vs -72. Block call sells (control) look the same. 3 cuts + control |
| 43 | term-structure inversion (front IV > back IV) | REFUTED | 9 episodes, BTC 20d after: +2.9, -7.7, +2.5, +13.0, -1.2, -0.9, -17.9, -2.3, -24.0%. Inverted days 5d median: H1 +37 vs -99 bp, H2 -285 vs -101 bp. Overlay refit gives it 0% weight (= MAIN) |
| 44 | quarterly expiry drift / max-pain pin | REFUTED (pin: BLOCKED) | Week into quarterly expiry, BTC: IS 2020-23 16 expiries 11 up median +2.3%; OOS 2024+ 11 expiries 3 up median -1.6% (flipped); all weeks median +0.19% hit 51%. Pin proxy (most-traded strike): moved toward it in 11/25, median gap 6.8% -> 5.6%. True open-interest pin needs Deribit historical OI per instrument (Tardis.dev `options_chain`, paid; or Amberdata / Laevitas) |
| 45 | volatility risk premium (DVOL minus 7d realized) | REFUTED | IS tercile cut-offs -12.0 / +3.2 vol pts. Sleeve Sharpe in top tercile: IS -1.64 (worst), OOS 6.11 (best): sign flips. Gate top tercile off (picked in IS): 67.1 / 3.05, IS 82.4 / 3.37, OOS 49.2 / 2.60; refit 72.4 / 2.72, OOS 42.3. Bottom tercile at 0.5 (not IS-picked): 66.4 / 2.96, OOS 55.6 / 2.83; refit 64.7 / 3.00, OOS 55.2 / 2.88. 2 variants |
| 51 | far out-of-the-money call share (>= 1.5x index; proxy for far-call open interest) | REFUTED (OI version: BLOCKED) | Median share 1.4%, p90 9.4%. Flag = top tercile of 10-day change. BTC 5d fwd on vs off: H1 6.6 vs 19.4 bp, H2 -70.6 vs -47.7 bp; worst close next 20d lower in both halves (H1 -562 vs -490, H2 -561 vs -397). Gate 50%: 67.7 / 2.99 / -12.5, OOS 56.1 / 2.85, ex top 10 days 55.4 / 2.73; gate 0%: 68.1 / 3.00 / -12.5, OOS 56.9 / 2.88, ex top 10 days 55.7 / 2.74. BUT on the 27 cut sessions the sleeve lost -19.1% (14 days) and would have made +22.0% (13 days): net the gate gives up return, and the sleeve leg alone gets worse (OOS 13.3% / 0.77 -> 12.0% / 0.74). The main-mix gain is a weighting artefact, not avoided losses. 2 variants |

## Notes per idea

- **41 put/call ratio.** Daily put/call amount ratio from the 08-09 UTC tape, trailing 60-day rank terciles. No stable direction across halves; both gates lower OOS.
- **42 block call buys.** Aggressor = `direction == 'buy'` on calls with amount >= 50 BTC (and >= 200 BTC). Block call sells as control. Forward BTC returns on block days are indistinguishable from other days.
- **43 term-structure inversion.** Front (<= 10d) vs back (25-45d) ATM IV from the tape. Episodes are mixed and the overlay version is never picked by the refit.
- **44 quarterly expiry.** Last-Friday-of-quarter expiries, BTC from Monday close to Friday 08:00 UTC. IS drift (+2.3% median) does not survive OOS (-1.6%).
- **45 volatility risk premium.** DVOL daily (new fetch) minus 7d realized from Binance daily. High premium was the worst sleeve regime IS and the best OOS.
- **51 far-call share.** Speculative far-OTM call buying rising fast is followed by slightly deeper 20-day drawdowns in both halves (the only consistent sign in this batch), but trimming the sleeve on those days costs as much as it saves. Re-test only with real open interest.

## Method

Event studies report medians, p10 and hit rate by half (never the mean alone). Gates scale the BTC sleeve legs (`btc sleeve gated`, `btc sleeve`)
via `xh.btcgate` with the signal lagged one session (`pv`), 30 bp per change; both main weights and a refit (mix_sweep objective) are shown.
Variants tried: 41: 2, 42: 3 + control, 43: 1 overlay, 44: 2 (drift, pin proxy), 45: 2, 51: 2.
