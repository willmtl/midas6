# Weekly QQQ double calendar: where real prints fill vs mid (2026-12-24)

Question (memory calendar-paper-trade-todo, `stack_cal_fill.md`): the stack's weekly double calendar pays only near mid; at
natural fills it loses. Before a live paper trade: where do real trades print on the calendar's own contracts?
Script `engine/experiments/calendar_fill_prints.py`, raw `calendar_fill_prints.txt`, prints `engine/.cache/calendar_fill_prints.parquet`,
per contract-day cache `engine/.cache/opt_tq/QQQ/` (new dir, added to `cache_share.sh` DIRS).

Legs rebuilt like `dcal_weeks`: short |delta| 0.15 put + call at ~7 DTE, long same strike ~30 DTE, entry on 15:50 chain,
exit at the front expiry, VIX prior close > 13. 155 cycles 2023-01..2026-12; ThetaData `option_history_trade_quote` (every
trade with the NBBO at that moment) for the 4 contracts on entry and exit days: 1.05M prints, 8.5M contracts.
phi = |price - mid| / half spread (0 = mid, 1 = natural), the same phi as `stack_cal_fill.md`. "$-weighted phi" = sum |price - mid| /
sum half spread (contracts-weighted), which is what the stack's fill cost scales with.

## Result: realistic phi about 0.65-0.7. Below the ~0.85 CAGR break-even but above the Sharpe break-even (~0.6). Marginal.
| fill window 15:40-16:00, size <= 10 | prints | at mid % | phi median | $-weighted phi | half spread |
|---|---|---|---|---|---|
| entry, long 30d (buy) | 1,763 | 20 | 0.50 | **0.43** | $0.020 |
| entry, short 7d (sell) | 1,530 | 15 | 1.00 | **0.69** | $0.010 |
| exit, long 30d (sell) | 1,800 | 12 | 1.00 | **0.67** | $0.015 |
| exit, short 7d (buy back) | 19,012 | 5 | 1.00 | **0.69** | $0.005 |

- Per cycle ($-weighted over its 8 contract-days, 15:40-16:00, size <= 10): median phi **0.68**, q25 0.52, q75 0.84; 77% of cycles < 0.85.
- **The 1-cent spread sets the floor.** 71% of prints are on 1-tick markets (mostly the cheap short leg) and fill at the touch (phi 1):
  nothing fits inside a 1c spread, but it costs only $0.005. Wider markets improve a lot: 3-5c phi 0.77, 6-10c 0.64, >10c 0.46.
- **Late day is better:** all-day phi 0.84; 15:45-15:55 0.65 (the stack's 15:50 entry is the right time).
- **Multi-leg prints (condition 130 / 131, complex orders) get $-weighted phi ~0.52**; single-leg electronic (18) 0.96. A calendar sent
  as one combo order should do better than legging in.
- Stable by year ($-weighted, all day): 2023 0.90, 2024 0.82, 2025 0.83, 2026 0.80.

## What it means for the stack (interpolating `stack_cal_fill.md`, live sizes c3)
- phi 0.68: CAGR ~41.0 vs 39.3 without the calendar (+1.7), Sharpe ~2.12 vs 2.15 (-0.03). OOS similar.
- So the calendar earns a little CAGR and slightly lowers Sharpe at realistic fills. It is worth keeping only if combo orders reach phi <= ~0.5
  (multi-leg prints suggest they can: ~0.52).

Limits: prints are other traders' fills. They show that liquidity exists at those prices, not that our resting limit gets filled (adverse selection:
a passive order at mid fills more often when the move goes against it). Leg prices, not combo prices. Phi applied evenly to all legs, as in stack_cal_fill.
Next: the live IBKR paper test (combo limit at mid, step 0.1 of the spread per minute from 15:40, log fill phi per leg). Target phi <= 0.5.
