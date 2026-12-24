# ETF borrow assumptions vs real IBKR fees 2016-2026 (2026-12-24)
Script: `engine/experiments/etf_borrow_check.py`, full table with yearly medians in `etf_borrow_check.txt`. Source: IBorrowDesk (IBKR fee %/yr,
one row per date, max over conids). No ETF had a day with 0 shares available. All are easy to borrow at IB except the fee spikes below.

| ETF | assumed | report | median | p90 | p99 | max | days above assumed |
|---|---|---|---|---|---|---|---|
| TQQQ | 1.0% | lev_etf_decay | 0.99% | 2.76 | 9.55 | 11.57 | 49% |
| SQQQ | 4.0% | lev_etf_decay | 1.21% | 3.40 | 5.14 | 10.29 | 7% |
| SPY | 0.5% | rsi2_hedged_overlay, rsi2_short | 0.26% | 0.42 | 0.93 | 2.03 | 5% |
| QQQ | 0.5% | rsi2_short, short books | 0.41% | 0.63 | 1.16 | 22.90 | 25% |
| IWM | 0.5% | hedge, rsi2_short | 0.77% | 1.23 | 1.87 | 6.67 | 76% |
| XL* sectors, DIA, EFA, EEM | 0.5% | rsi2_short | 0.28-0.48% | 0.45-0.76 | 0.6-1.8 | 1-11 | 5-42% |
| FXE/FXY/FXB/FXF/FXC/FXA/UUP | 1.0% | fx_carry | 2.6-4.5% | 4.9-24.3 | 6.9-56 | 10-71 | 87-99% |
| VXX | none (options only) | vxx_* | 3.00% | 3.46 | 27.95 | 40.16 | - |
| UVXY | none | short-vol ideas | 5.28% | 15.09 | 34.56 | 86.01 | - |
| SVXY | none | vol | 2.66% | 6.63 | 9.79 | 13.82 | - |

## Does any conclusion change?
- **lev_etf_decay (REFUTED): unchanged.** Real pair borrow is 0.96%/yr in 2020-23 and 1.49%/yr in 2024+, vs the 2.5% assumed: +1.0-1.5%/yr for the pair at 1x.
  At about 8% pair vol that is about +0.15 Sharpe. OOS stays negative at N=5 (-0.97) and N=21 (-0.47). A full overlay re-run needs the stack's ThetaData
  option caches, which are not in this worktree, so it was skipped (ThetaData avoided).
- **fx_carry (REFUTED): unchanged, and the real numbers are worse.** The short legs cost 3-4% median, up to 10-22% in some years (FXB 2026, FXC 2022-23), not 1%.
  This kills any later fix to the idea: shorting currency ETFs eats all the carry.
- **rsi2_short, rsi2_hedged_overlay: unchanged.** 0.5% is about right or high for SPY, QQQ, sectors and DIA. IWM runs 0.77% median: +0.27%/yr on the short
  notional, which is negligible for both short books and the IWM hedge.
- **VXX / UVXY / SVXY:** no report shorts the shares (the VXX studies use options). Any future short-vol share book must budget about 3% (VXX) to 5% (UVXY)
  median, with spikes of 28-86% during vol events, exactly when the short is losing.
