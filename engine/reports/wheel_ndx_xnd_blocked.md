# NDX / XND as the wheel's underlying (RESEARCH_LOG TODO 2026-12-21 #2): BLOCKED, no script written

Checked 2026-12-22 (code read only, no fetch: the single ThetaData session was held by another job).

Why engine/data cannot load it today:
1. **No index price series.** `data.bars(tk)` calls Polygon's stock aggregates `/v2/aggs/ticker/{tk}`; Polygon keys indices
   as `I:NDX` (Indices plan, not known to be on our key), and `bars("NDX")` would query a stock symbol. `Backtest`/`Ticker`
   need these daily bars (close, adj_close, indicators), and the QUOTE=15:50 surface needs `bars_5m` for the 15:45 spot.
   No NDX / XND bars of any kind are in engine/.cache.
2. **No index chains cached, entitlement untested.** engine/.cache/chain_eod holds QQQ and SPY only; no chain_1550 for any
   index. `chain_eod` / `chain_at` pass the ticker as the OCC root; NDX weeklies / PM-settled series list under the
   root `NDXP` (NDX itself = AM-settled monthlies), XND (Nasdaq-100 Micro, 1/100 NDX) lists only recently, so 2020-23 IS
   would not exist for it. Whether the ThetaData VALUE tier returns index-option quotes is unverified.
3. **The wheel model does not fit.** `wheel.py` assumes physical settlement (assignment -> shares -> covered calls,
   splits). Index options are cash-settled European: the test is pure put selling with cash settlement at the
   (AM or PM) settlement value, which needs its own settle rule, not a choose= hook.

To unblock (when a ThetaData session is free): probe `option_list_expirations(symbol="NDXP")` and one
`option_history_eod(symbol="NDXP", ...)` day; get an NDX price series (Polygon `I:NDX` if entitled, else EODHD
`NDX.INDX`); then write a put-only cash-settled loop (sizing on notional = strike x 100, settle at the expiry close).
