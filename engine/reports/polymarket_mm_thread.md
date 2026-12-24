# Polymarket crypto up/down market making: ideas from r/PredictionsMarkets thread (2026-12-24)

Source: Reddit thread "Steady PnL but I can't scale it" (pasted by user). OP: maker-only Rust bot on
Polymarket BTC/ETH/XRP/SOL up/down markets, AWS London, private-fiber Binance feed (Tokyo-London ~70 ms),
~$7k in Dec 1-23 (~$300/day, 20 of 23 days green), ~$750/month costs. Bigger quotes fill the same amount.

## Lessons from the thread
- Fill size is capped by taker flow, not quote size: bigger orders sit unfilled. Scale = more markets,
  expiries and price levels, or better queue position.
- Queue position decides PnL. Polydata (vendor, self-interested) on BTC 5-min, Dec 1-20: first maker at a
  level ~3.9% per $ filled in minute one; 8th place or later ~0.3%. Bots ~86% of maker volume.
- Every cancel/replace goes to the back of the queue: do not requote on tiny fair-value moves; join early,
  but older quotes get picked off more.
- Split PnL into spread earned, rebates, markout at +5/30/60 s after each fill; quote harder only where
  markouts are good. Also split by time to expiry and size ahead in queue.
- Top makers cancel in ~70 ms (30 ms of it from Binance); top 20 makers take 56% of maker profit.
- Hedge inventory delta on Binance instead of skewing quotes; correlated coins net out.

## Relevance to this repo
1. Polymarket market making itself: *Blocked.* No Polymarket book/trade data on disk, needs sub-100 ms
   infra and a Binance low-latency feed; outside the daily stack. Unblock: Polymarket trade archive
   (Polydata or own CLOB websocket recorder) plus a queue-aware backtester. Not attempted.
2. Markouts for our own option fills: the weekly double calendar only pays near mid (break-even ~0.85 of
   spread, engine/reports/stack_cal_fill.md). The planned IBKR paper trade should log, per leg, mid at
   fill and mid at +5/30/60 s, and how long the limit sat before filling. Folded into the calendar
   paper-trade TODO.
3. Capacity at size: check our option leg sizes against quoted bid/ask size at 15:50. Not run (chain_1550
   cache not linked in this worktree; quoted size column unchecked).
