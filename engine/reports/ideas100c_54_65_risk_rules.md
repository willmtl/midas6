# Ideas 54-56, 59-65: risk rules on the main strategy (2026-12-26)

Script: `engine/experiments/ideas100c/n54_65_risk.py` (harness `bh.py` plus the `n41_52_alloc.py` helpers; Docker, `deck-stack exec backend`).
Any cut goes to the stack unless a row says otherwise. Scaling costs 10 bp per unit change (30 bp on the BTC legs). New data: Cboe VX
futures settlement CSVs, `engine/.cache/cboe_vx/` (fetched with `ideas100c/fetch_vx.py`, added to `cache_share.sh` and DATA.md, published).

Baseline (rerun main, main weights): 60.3 / 2.66 / -12.4; IS 2020-23 70.5 / 2.93; OOS 2024+ 48.1 / 2.29; without the top 10 days 49.9 / 2.39.
Reference: the VIX/VIX3M > 1.05 gate (overlays x0.5) = 60.4 / 2.69; vs baseline -0.7/+0.03, +0.8/+0.04, +0.5/+0.04.

| idea | rule | full CAGR / Sharpe / DD | vs baseline IS / OOS / ex-top10 (CAGR, Sharpe) | max use | verdict |
| --- | --- | --- | --- | ---: | --- |
| 54 | semis <= 35% of overlay capital | 59.5 / 2.63 / -12.4 | -0.0/-0.00, -1.7/-0.07, -0.8/-0.03 | 98% | killed (binds on 14 days; no DD gain) |
| 55 | QQQ beta budget <= 1.0, trim overlays | 60.7 / 2.68 / -11.6 | -0.0/-0.00, +0.7/+0.05, +0.3/+0.02 | 98% | fails IS by a hair; OOS-only rule (binds 61 of 62 days OOS) |
| 56 | staggered re-entry after the VIX/VIX3M gate | 59.0 / 2.68 / -12.4 | -2.1/+0.03, -0.4/+0.01, -0.2/+0.03 | 84% | killed (vs plain gate: -1.4 / -1.3 / -0.7 CAGR) |
| 59 | GLD 10% from the overlays | 52.3 / 2.67 / -10.7 | -10.6/+0.05, -5.2/-0.05, -6.5/-0.00 | 98% | killed (kill line 67 CAGR) |
| 59 | CONTROL: same overlay cut, no GLD | 54.8 / 2.65 / -11.4 | -6.8/+0.07, -4.1/-0.10, -4.4/-0.01 | 88% | GLD vs control: -3.7 IS CAGR, -1.1 OOS |
| 59b | GLD 10% from the stack (reference) | 57.7 / 2.67 / -10.8 | -4.3/-0.05, -0.8/+0.08, -2.4/-0.00 | 108% | needs margin |
| 60 | BTC sleeve -15% from entry: out | 60.3 / 2.66 / -12.4 | 0 | 98% | moot: 0 stops in 94 episodes (worst -15% just short of the line) |
| 61 | buyback max 2 entries per name per month | 60.3 / 2.66 / -12.4 | 0 | 98% | moot: no name has 2 entries in a month |
| 61 | kill line: 12% name cap (idea 53 lead) | 59.2 / 2.66 / -11.7 | -0.5/+0.02, -1.8/-0.03, -1.2/-0.00 | 98% | for reference |
| 62 | Kritzman-Li turbulence gate | 57.2 / 2.63 / -12.4 | -4.9/-0.05, -1.2/-0.01, -2.0/-0.03 | 98% | killed |
| 62 | turbulence OR VIX/VIX3M | 57.0 / 2.63 / -12.4 | -5.4/-0.06, -1.0/-0.00, -2.2/-0.03 | 98% | killed (vs VIX/VIX3M gate: worse in all three) |
| 63 | buyback -3% intraday stop | 59.7 / 2.66 / -11.9 | +0.9/+0.04, -2.3/-0.07, -0.6/-0.01 | 98% | killed (OOS) |
| 64 | DVOL +20% in 5 days: BTC legs x0.5 | 59.7 / 2.65 / -12.4 | -1.1/-0.02, -0.1/-0.00, -0.6/-0.02 | 98% | killed (no tail gain) |
| 65 | VX1 > VX2: overlays x0.5 | 56.4 / 2.63 / -12.3 | -5.4/-0.02, -2.3/-0.05, -2.1/-0.02 | 83% | killed |
| 65 | VX1 > VX2 OR VIX/VIX3M | 56.3 / 2.63 / -12.3 | -5.5/-0.02, -2.3/-0.05, -2.1/-0.02 | 83% | killed (vs VIX/VIX3M gate: -4.8 / -3.1 / -2.6 CAGR) |

## Notes per idea

- **54.** SIC 3674 (SEC CIK map, plus the hivol SIC list as fallback): 5 of 126 shares-leg trades and 9 of 513 buyback trades are semis
  (AVGO, INTC, KLIC, MRVL, ON, SWKS, SYNA, TSM, TXN, VIAV). The cap binds on 14 days (4 OOS) and cuts semis by a median 40%. The 4 OOS
  days cost 3.4% (cuts winners). Max DD unchanged.
- **55.** Beta = 60-day beta of each overlay column's own stream (prior day) times its weight, plus the stack share times the stack's beta.
  Total median 0.33, max 1.34. It goes over 1.0 on 62 days, 61 of them OOS (BTC legs + stack in 2024-26). OOS +0.7 CAGR / +0.05 Sharpe,
  max DD -11.6 instead of -12.4. But IS is flat (it never fires), the gain is -5.1% without its 10 best diff days, and the beta is
  a shortcut (column-level, not per position). Not a pass. Watch item only, no gate tried (nothing in IS to tune on).
- **56.** Staggered re-entry keeps overlays cut on 163 days instead of 45. It loses to the plain gate in all three periods: the days
  after a VIX/VIX3M spike are the rebound days.
- **59.** Taking 10% for GLD from the overlays removes about 10% of overlay capital (median). The CONTROL (same cut, no GLD) shows
  most of the loss is from the cut: -6.8 IS CAGR. GLD adds Sharpe in IS only. Nowhere near the 67-CAGR kill line. GLD from the stack needs 108%.
- **60.** Both BTC sleeves (47 episodes each) never fall 15% from entry inside an episode (worst -15%, median -1%). Their own exits
  already cut before -15%, so the stop never fires.
- **61.** Since 2020 no name has filed 2 qualifying (>= 5% of cap, cap >= $1B) authorizations in one calendar month, so the rule
  never binds. (The 2024-03 concentration in the idea text was across days, not entries.)
- **62.** Turbulence (9 sector SPDRs + TLT + GLD, 252-day Mahalanobis) is above its trailing 90th percentile on 12% of days. It
  covers 30 of the 45 VIX/VIX3M gate days, and the extra days cost CAGR. It is worse alone and on top of the VIX/VIX3M gate.
- **63.** 484 of 513 buyback trades have intraday bars. The -3% stop fires on 117. Only 16% of stopped trades still closed green, so
  the noise kill line (> 30%) is passed. But stopping costs 27% in total (median -0.14% per stopped trade vs holding): IS +0.9 /
  +0.04, OOS -2.3 / -0.07. The IS gain is from 2020. Killed on OOS.
- **64.** DVOL (Deribit, from 2021-03) +20% in 5 days: 52 days, 24 episodes, but the BTC legs are on during only 24 of those days.
  No change to drawdowns, -1.1 IS CAGR. Killed.
- **65.** Cboe VX settlements 2018-10 on (100 monthly contracts). VX1 > VX2 on 16% of days (43 episodes), and it covers 44 of the 45
  VIX/VIX3M gate days. It flags all 17 gate episodes a day or more early, but the extra 300+ days cost 5.4 IS CAGR.
  It is faster but too wide. The VIX/VIX3M gate stays.

**Net:** no rule beats the baseline on all three. The QQQ beta budget (55) is the only one to improve OOS and the drawdown
without an IS cost, but it never fires in IS. Logged as a watch item, not a positive.
