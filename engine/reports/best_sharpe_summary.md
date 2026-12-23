# Best Sharpe so far (2026-12-23)
Goal "reach Sharpe 4" not met. "Raw" = plain Sharpe; "ex" = excess over bills (BIL), about 0.2 lower. IS 2020-23, OOS 2024+.

| what | Sharpe | IS | OOS | usable? |
|---|---|---|---|---|
| stack + 8 streams, 9 in all (`combo_lev.py`) | 2.43 ex | 2.62 | 2.23 | yes, best real result |
| live stack + RSI(2) carve-out | 2.42 raw (43.96% CAGR, -9.97% maxDD) | - | 2.20 raw | yes, live code drafted |
| stack alone "A+3D take 4x, wait" | 2.36 raw (44.90 / -10.98); 2.18 ex | 2.41 ex | 1.91 ex | live baseline |
| + shell shorts | 3.06 | - | - | no: shell shorts excluded |
| hindsight tangency, all streams (`tangency_bound.md`) | 3.10 ex | 3.89 | 3.40 | no: upper bound only |

Pick for live: stack + RSI(2) carve-out (code exists). The 9-stream blend adds only +0.01 for 8 more books.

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
