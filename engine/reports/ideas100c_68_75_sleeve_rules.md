# Ideas 68-71, 73-75: sleeve rules on the main strategy (2026-12-26)

Scripts: `engine/experiments/ideas100c/n68_75.py`, follow-up `n68_75b.py` (harness `bh.py` + `n41_52_alloc.py` helpers; Docker,
`deck-stack exec backend`). Raw output: `engine/reports/ideas100c_68_75_raw.txt`. Idea 72 (noise band on SPY / IWM) is in its own report.

Baseline (rerun main, main weights): 60.3 / 2.66 / -12.4; IS 2020-23 70.5 / 2.93; OOS 2024+ 48.1 / 2.29; without the top 10 days 49.9 / 2.39.

New legs take capital from the stack. **No margin:** the Cal-Maine (CALM) sleeve is sized at min(12%, free capital), where free capital
is 1 minus the overlays' use that day. Its peak use is 100%; the old idea-45 sleeve needed 110%. Sleeve scaling costs 10 bp per unit.

**Margin-free CALM reference ("45c"):** CALM 12% while the BLS egg price 3-month change is > +20%, with a 45-day lag after month-end.
It is on 16% of days over 6 episodes and scores 60.9 / 2.70 / -11.6. vs baseline: IS -0.1 / +0.01, OOS +1.2 / +0.08, without the top 10
days +0.6 / +0.04. It fails on IS by 0.1 CAGR.

| idea | rule | full CAGR / Sharpe / DD | vs baseline IS / OOS / ex-top10 (CAGR, Sharpe) | max use | verdict |
| --- | --- | --- | --- | ---: | --- |
| 68a | CALM gate and egg 1-month change >= 0 | 60.8 / 2.70 / -11.6 | -0.1/+0.01, +1.2/+0.08, +0.6/+0.04 | 100% | killed: same as 45c (only 2022 exits a month early, 21% vs 29%) |
| 68b | CALM latch to first 1-month change < 0 | 60.8 / 2.70 / -11.6 | same as 68a | 100% | killed |
| 69 | CALM out over its ex-dividend day (pre-tax) | 61.1 / 2.71 / -11.6 | +0.0/+0.01, +1.6/+0.10, +0.9/+0.05 | 100% | fragile: 3 ex-dates while on; +0.2 to +0.4 CAGR vs 45c |
| 70 | capitulation exit on DVOL < 90-day median | 56.4 / 2.61 / -12.4 | -4.4/+0.00, -3.5/-0.12, -3.4/-0.06 | 98% | killed: exits 2022-07-11 and gives up +67% of the 2022-24 episode |
| 70 | same, minimum hold 20 days | 56.4 / 2.61 / -12.4 | -4.4/-0.00, -3.5/-0.12, -3.4/-0.06 | 98% | killed |
| 71 | RSI(2) on the 3 most oversold top-50 names, 10% | 57.9 / 2.59 / -11.7 | -3.1/-0.09, -1.6/-0.06, -2.4/-0.08 | 99% | killed |
| 71 | CONTROL: RSI(2) on QQQ, 10% | 60.1 / 2.65 / -12.4 | -0.1/+0.00, -0.5/-0.02, -0.3/-0.01 | 98% | mega-3 vs QQQ: -3.1 / -1.1 / -2.1 CAGR |
| 71 | RSI(2) mega-3 at 20% | 55.4 / 2.47 / -11.2 | -6.3/-0.21, -3.4/-0.17, -4.9/-0.21 | 100% | killed |
| 73 | IBIT RSI(2) dip while BTC > 200-day, 10% | 59.0 / 2.59 / -12.4 | -2.1/-0.10, -0.4/-0.03, -1.3/-0.08 | 98% | killed |
| 73 | CONTROL: same capital in the ungated BTC sleeve | 64.3 / 2.62 / -13.2 | +6.0/-0.05, +1.5/-0.03, +2.4/-0.05 | 98% | dip vs control: -8.2 / -1.9 / -3.6 CAGR |
| 73 | IBIT RSI(2) dip at 20% | 57.6 / 2.46 / -16.1 | -4.4/-0.28, -0.9/-0.08, -2.7/-0.21 | 98% | killed |
| **74** | **CALM 6% + Vital Farms (VITL) 6%** | **62.3 / 2.74 / -11.6** | **+0.2/+0.01, +4.0/+0.19, +2.0/+0.09** | 100% | **passes, fragile (6 episodes)** |
| 74b | VITL 12% (CALM before VITL listed) | 63.8 / 2.77 / -11.6 | +0.5/-0.01, +6.8/+0.29, +3.3/+0.12 | 100% | fails IS Sharpe |
| **74c** | **74 plus CALM out over its ex-dividend day** | **62.5 / 2.75 / -11.6** | **+0.3/+0.01, +4.2/+0.20, +2.1/+0.09** | 100% | **passes, fragile (best variant)** |
| 74d | CALM + VITL halves, sleeve 8% | 61.7 / 2.72 / -11.6 | +0.1/+0.01, +2.7/+0.13, +1.3/+0.06 | 100% | passes, fragile |
| 74d | CALM + VITL halves, sleeve 16% | 63.0 / 2.77 / -11.6 | +0.3/+0.00, +5.4/+0.25, +2.6/+0.11 | 100% | IS Sharpe ties at +0.00 |
| 75 | CONTROL: buyback 12% per-name cap, cut to the stack | 59.2 / 2.66 / -11.7 | -0.3/+0.03, -2.0/-0.04, -1.1/-0.00 | 98% | the idea-53 cap |
| 75 | cap overflow to the next-ranked authorization | 58.8 / 2.65 / -12.0 | -0.8/+0.03, -2.3/-0.08, -1.3/-0.02 | 98% | killed: vs cap control -0.4 / -0.4 / -0.2 CAGR |

## Notes per idea

- **68: CALM exit at the egg peak.**
  - The egg 1-month change almost never turns negative inside an episode. Both exits match the fixed hold in 5 of 6 episodes.
  - In 2022 they exit in August instead of September. CALM made +21% to August and +29% to September.
  - No episode improves, so the idea dies on its own kill line.
- **69: CALM ex-dividend dates.**
  - 18 ex-dates since 2021. Only 3 fall while the sleeve is on: 2022-07, 2024-04 and 2025-04.
  - On those 3 days the mean ex-day total return (price + dividend) is -1.26%, against a mean yield of 2.25%. The price drops more
    than the dividend.
  - Exiting the close before costs 2 x 10 bp per event and gains +0.2 to +0.4 CAGR over 45c.
  - After tax: a 15% qualified-dividend tax on the 2.25% yield is another ~0.34% per event against holding through.
  - n = 3, so it is not a standalone rule. It is kept only as a detail of the CALM / VITL sleeve (74c).
- **70: capitulation exit on DVOL.**
  - n68_75.py read the wrong DVOL column (`t`), so its first run never exited. n68_75b.py fixes this; the fixed numbers are in the
    table.
  - DVOL starts 2021-03, so the 2020 episode cannot exit.
  - In 2022-24 DVOL drops below its 90-day median within 4 weeks of entry (2022-07-11). The exit keeps +0.4% of the episode's +67%.
  - This is exactly the kill line (it shortens the big winner). Killed.
- **71: oversold mega-caps in the RSI(2) sleeve.**
  - The mega-3 version is in the market 85% of days, against 12% for QQQ RSI(2).
  - Per $1 it earns IS +5.9% / OOS +30.3%, but only +0.6% without its 3 best days.
  - Its time in the market takes capital from the stack, which earns more. It loses to the QQQ control everywhere.
  - Note: the main strategy already gives RSI(2) weight 0.
- **73: IBIT RSI(2) dip buy.**
  - 36 trades (21 IS / 15 OOS), in the market 9% of days. Per $1: IS -29.7%, OOS +7.5%.
  - Spot BTC (Binance daily) stands in for IBIT before 2024.
  - Putting the same capital into the ungated BTC sleeve beats it by 8 IS CAGR. Killed.
- **74: Vital Farms (VITL) as the second egg name.**
  - VITL was listed 2020-07-31. On CALM-gate days VITL earns +66 bp/day (CALM +24); off the gate, VITL -16 bp/day (CALM +0.6).
  - **Excess returns per episode:**

    | episode | CALM | VITL |
    | --- | ---: | ---: |
    | 2020-06 | +5% | +5% (CALM stands in) |
    | 2022-06 | +28% | +56% |
    | 2023-02 | -0% | -11% |
    | 2024-02 | +2% | +138% |
    | 2024-11 | +24% | +36% |
    | 2025-03 | +8% | +1% |

  - **Concentration:**
    - VITL beats CALM in 3 of 5 real episodes. One VITL earnings run (2024-02..05) is most of the gain.
    - The gain over baseline is +8.3% in total, +4.97% without its 3 best diff days, and +1.05% without its 10 best.
    - +0.46% of it comes in IS (2020-23) and +7.87% in OOS.
  - **Gating:** the VITL-only sleeve fails on IS Sharpe. Halves plus CALM out over its ex-dividend day (74c) is the best variant that
    passes all three.
  - **Verdict:** passes the rule (beats baseline on CAGR and Sharpe in IS, OOS and without the top 10 days), but fragile.
    - 6 episodes; the IS edge is +0.3 CAGR / +0.01 Sharpe.
    - It needs a bird-flu egg spike to fire at all.
    - Paper-trade first.
- **75: buyback cap overflow.**
  - Of 372 days with a qualified authorization, only 91 have an unqualified same-day authorization to take the overflow. (The "days
    the cap binds 1609" line in the raw file counts non-buyback days too; ignore it.)
  - The next-ranked names are worse than cash. Killed.

**Net:**
- **Positive but fragile:** idea 74. Splitting the margin-free CALM sleeve into CALM + VITL halves gives 62.3 / 2.74; with CALM out over
  its ex-dividend days (74c) it gives 62.5 / 2.75.
- **Killed:** 68, 70, 71, 73 and 75. Idea 69 is too small (n = 3) to stand alone.
