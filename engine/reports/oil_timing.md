# Oil timing standalone: futures-curve rule and "short oil now", both refuted (2026-12-26)

Script: `engine/experiments/oil/oil_timing.py`. Raw output: `oil_timing.txt`.
User asks: "futures curve signal" and "we should probably be short oil rn".

## A. Futures-curve timing
Curve proxy: USO 63d return minus USL 63d return, prior close. USO holds the front month and USL a 12-month strip, so USO beating USL means backwardation. Hold USO or XLE only while backwardated, else cash earning 0. IS 2008-18, OOS 2019+.

| rule | USO IS Sharpe (hold / timed) | USO OOS | XLE IS | XLE OOS |
|---|---|---|---|---|
| backwardated > 0 (43% of days) | -0.42 / -0.34 | 0.38 / 0.14 | -0.03 / -0.21 | 0.46 / 0.28 |
| backwardated > +2% (19%) | -0.42 / -0.02 | 0.38 / 0.20 | -0.03 / -0.15 | 0.46 / 0.43 |
| contango < -2% (28%) | -0.42 / -0.18 | 0.38 / -0.16 | -0.03 / -0.08 | 0.46 / -0.06 |

Timed ex best 10 days: Sharpe -0.64 to +0.07. The only cell that holds up is XLE in deep backwardation, OOS (0.43 vs 0.46, DD -15% vs -66%). It is less risk from being out 81% of the time, not edge.

## B. Short oil after a big 1-year rally rolls over
State on 2026-12-22: WTI 86.64, 252d +52.5%, 63d -7.2%, 21d -1.1%. Event = first day WTI 252d > +X and 63d < 0, with 63 sessions between events. Data: FRED DCOILWTICO from 1986. Base rate over all days: 63d median +1.9%, down 45% of the time.

| X | n | fwd 63d median | down | pre-2010 median | 2010+ median |
|---|---|---|---|---|---|
| 40% | 16 | +6.4% | 44% | +13.8% (n 11) | -8.9% (n 5) |
| 60% | 10 | +12.9% | 40% | +13.8% (n 7) | |
| 80% | 3 | +6.9% | 0% | | |

The tails cut both ways: 2008-08 -46%, 2022-06 -26%, 1990-11 -32% against 2008-01 +31%, 2021-08 +27%, 1987-04 +20%.

SCO (2x inverse crude, the buy-only way to be short oil) held 63 sessions from each 2008+ event at X = 40%: -17.8, +13.4, +26.5, -28.5, +49.9, -27.2%. That is 3 wins of 6, median about -2%, and drawdowns of up to -37% along the way. The 2026-06-12 event, from the same kind of setup as now, lost 27%.

## Verdict
Both refuted. After a rally rolls over, oil has gone up more often than down; the 2010+ subset leans down but n is 5. There is no short-oil-now signal. The curve rule cuts drawdown but not Sharpe. It matches the earlier daily short-oil result (USO 2009+ Sharpe -0.96, RESEARCH_LOG).
