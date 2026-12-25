# Best Sharpe so far (2026-12-23)
Goal "reach Sharpe 4" not met. "Raw" = plain Sharpe; "ex" = excess over bills (BIL), about 0.2 lower. IS 2020-23, OOS 2024+.

| what | Sharpe | IS | OOS | usable? |
|---|---|---|---|---|
| stack + 8 streams, 9 in all (`combo_lev.py`) | 2.43 ex | 2.62 | 2.23 | yes, best real result |
| live stack + RSI(2) carve-out | 2.42 raw (43.96% CAGR, -9.97% maxDD) | - | 2.20 raw | yes, live code drafted |
| stack alone "A+3D take 4x, wait" | 2.36 raw (44.90 / -10.98); 2.18 ex | 2.41 ex | 1.91 ex | live baseline |
| + shell shorts | 3.06 | - | - | no: shell shorts excluded |
| hindsight tangency, all streams (`tangency_bound.md`) | 3.10 ex | 3.89 | 3.40 | no: upper bound only |
| Guarded Stack + Shells + **shares** on swing entries, f 10% per trade, w10%, marked daily (`swing_universe.py`, 2026-12-24) | 3.08 (base 2.90) | 3.30 | 2.77 (base 2.65) | not yet: paper-trade first; may overlap the stack's own swing exposure |
| ~~Guarded Stack + Shells + bull call on swing entries~~: 2.98 / OOS 2.68 was booked on the exit day; **marked daily, the best IS-picked spread is 2.30 / 2.30 / 2.32** (`bull_call_swing2.py`); legs by delta, 30-180d, IV rank, sizing (2026-12-24): ceiling 2.86 / IS 3.02 / OOS 2.64, never above shares | 2.30 | 2.30 | 2.32 | no: below base |

Pick for live: stack + RSI(2) carve-out (code exists). The 9-stream blend adds only +0.01 for 8 more books.

## Bull call on swing entries (2026-12-24, `engine/reports/bull_call_all.md`)
The only bull call variant, out of every universe tested, that does not lower the stack out of sample.
**Superseded (round 2, daily marks):** every bull call variant falls to 1.9-2.3 once marked daily; the same entries in shares give 3.08 / IS 3.30 / OOS 2.77. Calls work per trade when IV is cheap vs realized vol (median +82% vs +0.7% when rich) but lose to shares at equal risk. Details: engine/reports/bull_call_all.md, rounds 2 and IV study.
- Signal: pullback10 swing entry (4% rule). Stock 20-40% below its 252d high; RSI(14) 2nd dip below 35 in the last 10 sessions (lower close, RSI not lower); RSI crosses back above 35 on a +4% day. Then enter on the first close >= 3% below the signal close within 10 sessions.
- Spread at the 15:50 quote on the entry day: buy the ~ATM call, sell the +5% (or +10%) call, expiry nearest 30 calendar days, long at the ask / short at the bid. Hold to expiry.
- Size: 10% of sleeve equity per trade; the sleeve is 10% of the account, the rest in Guarded Stack + Shells. At 20% the OOS result falls below base.
- Result on 88 of 163 trades (28 names): blend 2.98 / IS 3.19 / OOS 2.68 vs base 2.90 / 3.08 / 2.65. Still +17-27% per trade without the 5 biggest wins.
- Caveats: only 14-16 OOS trades; the variant was picked after seeing the table; P&L booked on the exit day (no daily marks). Next: all ~100 names, daily marks, then paper trade.

## RSI(2) carve-out
- What: a 16th sleeve inside the same account, taking money out of the wheel's cash. Not extra leverage.
- Universe: SPY, QQQM (stands in for QQQ: the wheel owns QQQ shares), XLU, XLP, XLV, IWM, DIA, XLK, XLF, XLI, XLB, XLY,
  XLE, EFA, EEM.
- Buy: an ETF closes with RSI(2) < 10 while above its 200-day average (a sharp 1-3 day dip in an uptrend), 1/15 of capital.
- Sell: at the first close above its 5-day average (usually 2-5 days later).
- Capital: USD cash + SGOV + QQQ shares + these ETFs. While an ETF is held, the wheel and the overlays size smaller.
- Why it helps: dips mean-revert in index ETFs; corr with the stack is 0.16, invested only part of the time. Alone 0.92 ex
  (IS 0.76, OOS 1.13). It lowers CAGR a little (44.90 -> 43.96%) but raises Sharpe (2.36 -> 2.42) and cuts maxDD (-10.98 -> -9.97%).
- Live: `engine/live/rsi2_live.py` (`docker compose run --rm rsi2 [--dry | --live]`), after overlays_live.py, 15:30-16:00.
  Limit order at the mid; drafts by default; drafts an SGOV sell when USD cash is short; skips buys when excess liquidity
  < 20% of net liq; loop guard of one order per ETF per day.
- Not done yet: never run against IBKR; do a paper `--dry` run first.

## Tried and refuted this push (reports in engine/reports/)
combo_all, combo_lev, btc_basis, rsi2_wide, rsi2_puts, rsi2_stocks, rsi2_short, tsy_month_end, night_day_misc,
russell_recon_bound, tangency_bound. Paths left: paid data only (Russell membership, futures/FX tick data).

- Long-only (no shorts) best, 2026-12-25: guarded stack+swing 65% + shares on swing entries 10% + RSI(2) 25%, 2.79 excess (IS 2.99, OOS 2.56); x1.5 48% CAGR / -10.9% DD. Regime-switched weights overfit. `combo_longonly_regime.md`.
- Long-only round 3, 2026-12-25: guarded stack+swing 40% + shares on swing entries 10% + buyback day trade 10% + noise-band long-only 40%: 3.10 excess (IS 3.33, OOS 2.81, ex top 10 2.92); x1.5 39.8% CAGR / -7.2% DD. Static beats every regime switch.
- 50% CAGR long-only, 2026-12-25: guarded stack+swing 100% + shares 0.1 + buyback 0.1 + noise-band long-only 0.4 overlay: 54.0% CAGR / 2.96 / -11.3% (OOS 50.1% / 2.64).
