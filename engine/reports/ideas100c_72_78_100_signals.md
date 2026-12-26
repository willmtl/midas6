# Ideas 72 and 78-100 (except 93 / 99): new signals on the main strategy (2026-12-26)

Ideas from `engine/reports/new_ideas_2026-12-26b.md`. Ideas 76 and 77 are blocked (`ideas100c_76_77_egg_data_blocked.md`). Ideas 93 and
99 (wheel variants) have their own report: `ideas100c_93_99_wheel_variants.md`.

Scripts are in `engine/experiments/ideas100c/` and run in Docker (`deck-stack exec backend`):
- `n78_100.py`: ideas 78-92, 94-96 and 100.
- `n97_skew.py`: idea 97.
- `n72_noise.py`: idea 72.
- `n98_ibit_wall.py`: idea 98.
- `fetch_68_100.py`: data fetches.

The harness is `bh.py` + `n41_52_alloc.py` + `n68_75.py`. Raw output: `ideas100c_72_78_100_raw.txt` and `ideas100c_97_skew_raw.txt`.

## Method

**Baseline** (rerun main strategy, main weights): 60.3 / 2.66 / -12.4.
- IS 2020-23: 70.5 / 2.93.
- OOS 2024+: 48.1 / 2.29.
- Without the top 10 days: 49.9 / 2.39.

**Pass rule:** beat the baseline on CAGR and Sharpe in IS, in OOS and without the top 10 days.

**Capital:** new sleeves are sized at min(size, free capital). Peak capital use is 100% or less (no margin).

**Overlay trims:** "overlays x0.5" halves the overlays on gate days, the same mechanism as the VIX/VIX3M > 1.05 rule.
- Each trim is also compared with that VIX/VIX3M rule run alone, the "41 reference": 60.4 / 2.69.
- The Cal-Maine (CALM) ideas are compared with the margin-free CALM-on-egg-price sleeve, the "45c reference": 60.9 / 2.70.

Deltas are vs the baseline as CAGR / Sharpe for IS, OOS and without the top 10 days.

## Results

| idea | rule | full CAGR / Sharpe / DD | IS | OOS | without top 10 | verdict |
| --- | --- | --- | --- | --- | --- | --- |
| 72 | noise band SPY long-only, 30% sleeve, 0.3 bp/side | 49.3 / 2.58 / -9.8 | -12.3/-0.13 | -9.5/-0.01 | -9.9/-0.10 | killed |
| 72 | noise band IWM long-only | 46.0 / 2.42 / -10.6 | -16.8/-0.32 | -11.5/-0.14 | -13.0/-0.27 | killed (IWM negative even at 0 cost) |
| 72 | noise band SPY, short side bought as inverse ETF | 50.2 / 2.64 / -10.7 | -11.1/-0.08 | -8.9/+0.06 | -9.0/-0.04 | killed (beats the same-capital control) |
| 72 | noise band SPY+IWM, inverse ETF | 47.3 / 2.50 / -11.5 | -15.2/-0.25 | -10.5/-0.04 | -11.7/-0.19 | killed |
| 72 | CONTROL: 30% cut, zero P&L | 47.9 / 2.55 / -10.0 | -15.0/-0.20 | -9.5/+0.03 | -11.1/-0.13 | |
| 78 | NASS egg-layer flock -> CALM | | | | | **blocked**: QuickStats needs an API key (none) |
| 79a | Wikipedia avian-flu pageview spike -> CALM 12% | 58.9 / 2.62 | -2.4/-0.07 | -0.3/+0.01 | -1.0/-0.04 | killed (only 3 of 6 spikes had an egg move) |
| 79b | avian-flu spike OR egg gate | 59.3 / 2.65 | -2.0/-0.05 | +0.1/+0.03 | -0.6/-0.01 | killed |
| 80 | egg / feed PPI (WPU029) 3-month > +20% -> CALM | 60.9 / 2.70 / -11.6 | -0.1/+0.01 | +1.2/+0.08 | +0.6/+0.04 | killed: same as the 45c reference (+0.0 everywhere) |
| 80 | egg / (corn + soybean meal) | 60.0 / 2.67 / -11.6 | -1.6/-0.04 | +1.1/+0.07 | -0.2/+0.01 | killed (vs 45c -1.5 / -0.1 / -0.8) |
| 81 | BLS average-price template scan (11 item -> stock pairs) | | | | | killed: no pair passes Bonferroni \|t\| > 2.84; only whole chicken and ground beef ever trigger (1 entry each) |
| 82 | lumber PPI falling -> ITB 5% | 60.2 / 2.66 | +0.2/-0.01 | -0.4/-0.01 | -0.2/-0.01 | killed |
| 83 | CALM price per dozen from XBRL | | | | | **blocked**: not in the standard XBRL facts (only in the MD&A text) |
| 84a | buyback leg: drop names whose share count did not fall (dei) | 59.5 / 2.65 | +1.1/+0.04 | -3.0/-0.10 | -0.9/-0.02 | killed |
| 84b | buyback leg: keep only share count fell | 55.9 / 2.53 | | | | killed |
| 85 | skip Reg SHO threshold names | = baseline | 0 | 0 | 0 | killed: 0 trades excluded |
| 86 | skip shares-leg entries within 60 days after a dividend cut | 60.2 / 2.66 | -0.2/-0.01 | +0.0/+0.00 | -0.1/+0.00 | killed: 1 trade excluded (a +20% winner) |
| 87 | IBKR 1-minute QQQ bid/ask spread signal | | | | | **parked**: bid/ask history only from 2026-05-04 (163 days) |
| 88 | crash-breadth washout clears the VIX gate early | 60.5 / 2.67 | -0.1/-0.00 | +0.5/+0.02 | +0.1/+0.01 | killed (fails vs the 41 reference) |
| 89 | new-52-week-low spike -> shares entries x1.5 | 61.8 / 2.59 | +1.8/-0.12 | +1.1/-0.00 | -0.5/-0.08 | killed: needs 129% capital; 22 of 68 size-ups in 2020-03 |
| 90 | MSTR / COIN borrow-fee jump -> ungated BTC sleeve x0.5 | 59.2 / 2.64 | -2.2/-0.04 | +0.2/+0.01 | -0.9/-0.02 | killed |
| 91 | 10-year auction tail > 2 bp -> overlays x0.5 next session | 59.2 / 2.63 | -1.2/-0.03 | -1.2/-0.04 | -1.1/-0.04 | killed (30-year leg impossible: DGS30 not on disk) |
| **92** | **repo stress SOFR - IORB > 5 bp -> overlays x0.5** | **61.4 / 2.70** | **+1.6/+0.06** | **+0.3/+0.02** | **+1.0/+0.04** | **passes, fragile** |
| 92 | same, > 10 bp (29 sessions, 14 episodes) | 61.0 / 2.69 | +0.8/+0.03 | +0.6/+0.03 | +0.7/+0.03 | passes, fragile |
| 92 | same, > 15 bp (8 sessions, 5 episodes) | 60.7 / 2.68 | +0.5/+0.02 | +0.2/+0.01 | +0.3/+0.01 | passes, fragile |
| 92 | > 5 bp without the 2020-03 days | 60.5 / 2.67 | +0.0/+0.00 | +0.3/+0.02 | +0.1/+0.01 | fails IS: the IS gain is 2020-03 only |
| 94 | GLD covered call | | | | | **blocked**: needs a GLD sleeve in main; a 10% GLD sleeve costs -4.3 IS CAGR (idea 100 control) |
| 95 | Wikipedia Bitcoin pageviews top decile -> BTC sleeve x0.5 | 58.4 / 2.63 | -2.6/-0.03 | -1.2/-0.03 | -1.8/-0.03 | killed |
| 95b | same on all BTC legs | 56.3 / 2.59 | | | | killed |
| 96a | Wikipedia "Stock market crash" spike -> overlays x0.5 | 60.5 / 2.70 | +0.9/+0.08 | -0.8/-0.02 | +0.6/+0.05 | killed (OOS) |
| 96b | crash spike OR VIX gate | 60.4 / 2.71 | +0.0/+0.06 | +0.1/+0.02 | +0.5/+0.05 | killed: IS CAGR +0.0, -12.1% without the 10 best diff days, fails vs the 41 reference |
| 97a | CBOE SKEW lowest decile -> 180-DTE 0.05-delta QQQ put, 0.25% (17 puts) | 59.3 / 2.66 | -1.5/-0.01 | -0.5/+0.01 | -0.8/-0.00 | killed |
| 97b | SKEW highest decile (27 puts) | 58.8 / 2.67 | -1.9/-0.03 | -1.1/+0.06 | -1.0/+0.01 | killed |
| 97c | SKEW lowest quintile (24 puts) | 58.9 / 2.65 | -1.7/-0.00 | -1.2/-0.02 | -1.2/-0.01 | killed (the puts lose 4-6.5% of equity; control about -0.1) |
| 98 | IBIT covered call at the open-interest wall (wall at least 2x median, 0.10-0.30 delta) | 60.8 / 2.68 | +0.0/+0.00 | +0.9/+0.04 | +0.4/+0.02 | killed: vs the covered-call lead (idea 47) -0.2 / -0.01 OOS |
| 98 | wall at least 3x / 1.5x median; delta 0.15-0.25 | 60.8-60.9 / 2.68 | +0.0 | -0.2..-0.0 vs lead | | killed |
| 100 | real-yield gate on a GLD 10% sleeve | 58.4 / 2.64 | -2.9/-0.06 | -0.8/+0.02 | -1.7/-0.03 | killed (gate vs ungated GLD +1.4 / +0.0 CAGR) |

## Notes

- **72: noise band** (`noise_band.py` rules, checks every :00 / :30 from 10:00 to 15:30, flat at 16:00).
  - Standalone Sharpe at 0.3 bp/side:
    - SPY long-only: 0.77 (IS 1.19, OOS 0.04).
    - IWM long-only: -0.75. IWM loses at every cost.
    - QQQ long-only: 1.02.
  - At 1 bp/side, SPY long-only goes negative OOS (-0.42) and is -7% without its top 10 days. The kill rule (cost above 0.3 bp
    erases it) holds for SPY.
  - As a 30% sleeve, every version is about 10 CAGR below the baseline, because the capital comes out of the stack. Beating the
    same-capital control (SPY inverse +3.8 / +0.6 CAGR, QQQ inverse +5.2 / +4.3) is not enough.
  - The inverse-ETF short side is approximated as -1x the index's intraday move. Real SH / RWM spreads are wider.
  - Same conclusion as the QQQ noise band in `dsr_leads.md`.
- **92: repo stress.**
  - Uses FRED SOFR and IORB (IOER before 2021-07).
  - At > 5 bp: 59 in-sample sessions. 4 of them are in 2020-03; the rest are 2024-09 .. 2026-12 (quarter-ends and the 2025-10 funding
    squeeze).
  - Robustness checks:
    - The IS gain comes only from the 2020-03 days. Without them, IS is +0.0.
    - The difference vs baseline without its 10 best diff days is -2.5% at 5 bp, -1.1% at 10 bp and -0.6% at 15 bp.
    - At 5 bp it fails OOS vs the VIX/VIX3M reference.
  - Verdict: monitor or paper-trade as a second crash flag next to VIX/VIX3M. Not a live change.
- **98: IBIT open-interest wall.**
  - IBIT open interest (ThetaData) covers 2024-11-20 .. 2026-12-24.
  - At 2x median, 12 of 19 calls move to the wall. The wall sits further out of the money (median delta 0.16 vs 0.20), so median
    premium drops from +48 bp to +33 bp per call.
  - IS is identical by construction. On only 19 calls, the result says nothing either way.
- **Data fetched this round** (all in the shared store, listed in DATA.md and `cache_share.sh`):
  - FRED series via fredgraph: feeds PPI, lumber, SOFR, IORB, DGS10. WPU0291x are not on FRED.
  - CBOE SKEW history.
  - Wikipedia pageviews.
  - Polygon 1-minute SPY / IWM bars.
  - Treasury 10- / 30-year auctions.
  - ThetaData IBIT open interest.

## Verdict

- **Positive but fragile** (in `docs/ideas100_positive.md`): 92, the repo-stress overlay trim. Also 74 / 74c and the 99 open-interest
  wall from the sibling reports.
- **Blocked:** 78 (NASS needs an API key), 83 (no XBRL fact), 87 (parked: bid/ask history under 2 years), 94 (needs a GLD sleeve).
- **Killed:** every other idea.
