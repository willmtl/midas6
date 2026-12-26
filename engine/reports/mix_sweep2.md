# Follow-ups on the main strategy (idle capital to the stack), 2026-12-25

Script: engine/experiments/swing_wheel/mix_sweep2.py, full output in mix_sweep2.txt. Base: adopted mix (mix_sweep.md, IS Sharpe >= 3.1)
at full 67.3% / 2.97 / -12.5%, OOS 55.3% / 2.80. Objective for every refit: max IS CAGR with IS Sharpe >= 3.1. No leverage.

| idea | full CAGR / Sharpe / DD | OOS | verdict |
|---|---|---|---|
| adopted | 67.3 / 2.97 / -12.5 | 55.3 / 2.80 | baseline |
| 1. stack's idle half (vol guard days, 12% of days) to overlays, refit all | 71.5 / 2.95 / -12.5 | 55.1 / 2.76 | no: gain is IS only |
| 1. reference: stack guard off | 71.0 / 2.96 / -12.5 | 57.4 / 2.68 | no: lower OOS Sharpe |
| 2. noise band funded only on filter-on days (80% of days), refit | 67.3 / 2.97 / -12.5 | 55.3 / 2.80 | no effect: refit still gives noise band 0% |
| 1 + 2 refit | 72.2 / 2.92 / -13.1 | 53.7 / 2.68 | no |
| 4. below VXN 20 the stack's slice goes to QQQ shares | 69.3 / 2.99 / -12.2 | 56.3 / 2.75 | marginal lead |
| 4. below VXN 14..22 the stack's slice to bills | 67.2 / 2.97 (VXN 14 = never) | 55.0 / 2.79 | no: every cut fails Sharpe 3.1 |

4 (user idea: put selling is worth little when QQQ vol is low). VXN (QQQ implied vol, yesterday's close) was below 15 on 1 day since
2020, so "10% vol" never happens in implied terms. At VXN 15-20 the stack still earns: IS 34%/yr excess, Sharpe 3.46 (131 days); OOS
17.7%/yr, Sharpe 1.36 (273 days). QQQ shares earn more there (IS 49.6% / 3.73, OOS 21.1% / 1.42), so switching to shares, not to
bills, is the only version that helps. The threshold (20) was picked on IS, where it covers 14% of days; OOS it covers 37%. The
gain is +1 point of OOS CAGR with lower OOS Sharpe. Not adopted; worth a paper/rerun once 2027 data is in.

3. Bootstrap (1000 paired stationary-block paths, mean block 20 days): adopted CAGR 5th/50th/95th 48 / 68 / 90%, Sharpe 2.31 / 2.97
/ 3.57, DD -18 / -13 / -9%, P(DD < -20%) 2%. It beats the stack alone on CAGR in 100% of paths and on Sharpe in 92%, but has a
smaller DD in only 25%. The levered 58.1% mix: 41 / 58 / 79%, Sharpe 2.36 / 2.99 / 3.62.
Refits on 40 resampled IS samples: shares leg median 46% (10th-90th 30-83, adopted 72), buyback day trade 26 (0-38; zero in 28%),
bull call 4 (0-14), BTC sleeve gated 24 (8-30), BTC sleeve 22 (14-28), capitulation buying 30 (0-54; zero in 20%); noise band,
RSI(2), CEF ~0. OOS of those refits: CAGR median 53.5% (10th 44.0, 90th 57.2), Sharpe 2.60 (2.33-2.73), all above the stack alone
(41.1 / 2.40). So the shape is stable (shares leg + BTC legs + buyback day trade), but the adopted 55.3% OOS is near the top of the
refit range: expect ~50% CAGR, Sharpe ~2.6 going forward, not 67%.
