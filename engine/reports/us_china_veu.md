# US, China and the world ex-US (VEU), with and without Canada (2026-12-25)

Scripts: `experiments/us_china_veu.py`, `experiments/veu_ex_canada.py`. Yahoo dividend-adjusted USD, 2007-04 to 2026-11 (monthly returns) and
weekly correlations. xCA = 70% EFA (developed ex US and Canada) + 30% EEM (emerging), monthly rebalanced: VEU without Canada.

## Verdict: they move together in the same week, none predicts the next; adding China or VEU to SPY did not help

| Weekly correlation | 2007-14 | 2015-20 | 2021-26 |
|---|---|---|---|
| SPY / VEU | 0.90 | 0.89 | 0.80 |
| SPY / xCA | 0.91 | 0.88 | 0.79 |
| SPY / FXI | 0.70 | 0.63 | 0.36 |
| FXI / xCA | 0.82 | 0.78 | 0.61 |

| 2015+ | CAGR | Sharpe | Max DD (monthly) |
|---|---|---|---|
| SPY | +13.1% | 0.90 | -24% |
| VEU | +7.4% | 0.57 | -28% |
| ASHR | +1.7% | 0.19 | -45% |
| FXI | +0.0% | 0.12 | -57% |

- **Lead-lag:** 22 week / month pairs; nothing tradable. Largest 2015+ |t| 2.1 (VEU -> SPY month, -0.18), sign opposite to before 2015.
- **SPY down > 3% in a week (2015+, n 38, mean -5.1%):** VEU -4.1%, FXI -3.0%, ASHR -3.1%. China falls less but still falls.
- **Mixes:** 80/20 SPY/VEU 0.86, 90/10 SPY/ASHR 0.87, 80/20 SPY/FXI 0.79 Sharpe vs 0.90 SPY alone; no lower drawdown.
- **Rotation refuted:** strongest of SPY / VEU / FXI over 1-12 months, 32 variants: none beats SPY's 0.90 Sharpe 2015+. Best SPY/VEU 3m or cash 0.78, p 0.15.
- SSE above its 10-month average: better next month for SPY / VEU / EEM in both halves, but 2015+ t is only 0.8-1.0.
- Lunar New Year window: VEU +1.2% 11/12 2015+, but SPY +1.8% 10/12 in the same windows, so no China edge in VEU.

## Dropping Canada

- Canada is about 6-9% of VEU by weekly fit (R2 0.985-0.998). VEU and xCA correlate 0.99+.
- CAGR 2007+: VEU +4.9%, xCA +4.5%, EWC (Canada) +6.2%. 2021-26: +8.2 / +7.6 / +13.2%. Removing Canada cost ~0.4-0.6%/yr, and changes nothing else.
- SPY / xCA rotation at 1 / 3 / 6 / 12 months: no version beats SPY's Sharpe in 2015-20 or 2021-26.

## Limits

- US outperformance since 2007 is one long regime; low past VEU return is not evidence about the next decade.
- 70/30 is a fixed approximation; the fitted emerging share rose from 0.19 to 0.29. SSE weekly numbers miss Friday's US session.
