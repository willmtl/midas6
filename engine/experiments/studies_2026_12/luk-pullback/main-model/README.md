# Main model rebuilt without the Windows cache

`model.py` rebuilds the repo's main model (weights W1, VIX/VIX3M gate, idle money in the stack) from committed files and free data.
Run: `python3 model.py <midas6 checkout> in.pkl btc.csv` (check table), `python3 filt.py <midas6 checkout> in.pkl btc.csv` (filters; set PART=1 or 2 to split the luck test).

| Part | Source here | Same as the full model? |
|---|---|---|
| Stack | `backend/_stack_equity.csv`, column "A+3D take 4x, wait" | Yes for the logged stack. It is not the later rerun behind the 60.3% / 2.66 baseline |
| 4% trades | `engine/reports/swing_borrow_split_rows.csv` (all 162 real trades since 2020) | Same trades; daily paths from Yahoo closes |
| 3%-day trades | rebuilt with `swing_dump3.py`'s rule | 10 trades here, 9 in the model |
| Buyback sleeve | `engine/reports/buyback_authsize_rows.csv` | Yes |
| Bitcoin sleeves | repo scripts on Coin Metrics / Binance data, Yahoo prices | Positions match the research log |
| Bull call sleeve | missing (4% weight, needs option chains); its money stays in the stack | No |
| Noise band, RSI2, CEF | left out, weight is zero in the model | No effect |

`LATE = 1` in `model.py` books each shares-sleeve return one session late, which is what the repo's `mat()` / `mat2()` do (`booking.py` shows it). `LATE = 0` is the true date.
To test a buyback rule, change `bb` (daily mean of that day's trades net of 10 bp) before calling `model(ALL, ALL)`.
Not rebuilt: combo_longonly3_S.parquet, combo_all_X.parquet, shell_shorts.csv, n0102_stack_base.csv, option chains, buyback_panel.csv.
`in.pkl` is a Python pickle written by `build.py`.
