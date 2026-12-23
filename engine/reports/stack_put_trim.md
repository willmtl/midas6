# List 11 #1: one fewer QQQ put vs a gap-sized put-spread hedge (live stack)

Script: `engine/experiments/swing_wheel/stack_put_trim.py` (run via `_run_cached.py`); output `stack_put_trim.txt`, `stack_put_trim_rows.csv`.

## Test
- Live stack replay (stack_orders_dump prefix + `stack_ns.pkl`), 159 wheel put sales, median 14 contracts.
- "Expensive protection" = the put's 15:50 mid IV at sale in the top third of earlier sales (past only, >= 20 earlier): 30 sales (IS 20, OOS 10).
- trim: sell one put fewer (forgo that contract: bid at sale minus buyback ask / expiry intrinsic; assignment path ignored).
- hedge: buy a ~2%/~8% OTM put spread at the same expiry (ask/bid), sized so its -5% gap payoff equals one put's -5% gap loss (median 1.05 spreads, $190 debit).

## Result (CAGR / Sharpe / maxDD; full | IS 2020-23 | OOS 2024+)
| variant | full | IS | OOS |
|---|---|---|---|
| current | 46.22 / 2.34 / -10.95 | 48.48 / 2.47 / -8.24 | 43.35 / 2.17 / -10.95 |
| expensive trim | 46.29 / 2.34 / -10.95 | 48.47 / 2.47 / -8.24 | 43.52 / 2.18 / -10.95 |
| expensive hedge | 46.31 / 2.34 / -10.95 | 48.60 / 2.47 / -8.24 | 43.40 / 2.18 / -10.95 |
| every-sale trim | 46.18 | 48.36 | 43.40 |
| every-sale hedge | 46.21 | 48.52 | 43.27 |

- $ (expensive): trim +1312 (IS -117, OOS +1429), median -111; one trade +3866 carries it, rest -2554. Hedge +1035 (IS +1369, OOS -335), median -44; top trade +2465, rest -1431.
- Gap cover at equal modeled loss: at -5% the spread offsets the trimmed put exactly (by construction); at -10% it covers ~72% (p10 80%) since the short 8% leg caps it.
- maxDD unchanged in every variant: the stack's worst drawdown isn't driven by a single extra QQQ put.

## Verdict
Null. Both changes move CAGR by < 0.2pt, both are single-trade driven (median trade negative), and they don't agree IS vs OOS. Keep the full wheel put count; no hedge overlay.
