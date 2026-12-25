# When does China beat the US? (2026-12-25)

Script: `experiments/china_vs_us_when.py`. Monthly China minus SPY to 2026-11. China = SSE Composite in USD (price only, so ~2%/yr short), FXI, ASHR.
14 conditions known at month-end, scored on the next month, to 2014 (from 2002) vs 2015+; 70 gap tests.

## Verdict: in rare bursts, not reliably forecastable

- SSE in USD beat SPY in 3 of the last 12 calendar years (2015, 2020, 2025; 2026 partial, behind). Average gap: +3.8%/yr to 2014, -10.9%/yr 2015+.
- **Bursts** (total %, SPY / SSE USD / FXI): 2005-06..2007-10 +35 / +510 / +295; 2008-10..2009-07 +4 / +98 / +69; 2014-06..2015-05 +9 / +126 / +33;
  2024-01..2025-09 +41 / +39 / +95. After three of them: 2007-10..2008-10 -36 / -68 / -65; 2009-07..2014-06 +119 / -34 / -1; 2015-05..2018-12 +28 / -51 / -11.
  Dates picked in hindsight.
- **Month:** February is the best (SSE minus SPY +2.8% t 2.0 | +1.6% t 1.3), the Lunar New Year effect. FXI does not share it (0.0 | -0.8%).
  Since 2015 May-July is weak (July -3.9%, May FXI -2.9%), but July was good before 2015.
- **Only lead with the same sign in both halves and all series: US 10-year yield lower than 6 months ago.** Gap t +0.6 / +2.3 (SSE), +0.6 / +1.3 (FXI),
  +2.7 (ASHR 2015+). ASHR minus SPY next month +0.78% (ahead 54%) vs -2.05%. With 70 tests, t 2.7 is expected by luck; SSE was still ahead only 43% of the time.
- China's own momentum worked to 2014 (SSE up 12m: +1.99% vs -0.75%, t 2.0) and reversed sign after.
- Not useful: dollar trend, copper, yuan, SPY weakness, China having lagged > 30 points over 3 years ("cheap after lagging").
- Dollar in the same month: FXI minus SPY +0.4% when it falls, -2.0% when it rises (2015+). Describes, does not forecast.
