# High IBKR fee as an avoid / sell flag for longs (2026-12-25)

Script `engine/experiments/fee_shock_long.py` on `fee_shock_short_rows.csv`; output `fee_shock_long.txt`.
- High-fee names do fall, more the higher the fee: 20-session long median, price >= $10: fee 50% -0.5% (n 2041), 100% -1.0% (n 890), 200% -7.6% (n 300; IS -4.9 / OOS -13.0); 200% at >= $5 -17.5% (OOS -24.0). Ex-top5% more negative everywhere.
- Shorting loses only because the borrow fee exceeds the drop (fee_shock_short.md).
- Use: exclude / exit longs whose IBKR fee first reaches 200%. Not a standalone trade.
