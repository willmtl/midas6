# SSE Composite patterns for investing in China (2026-12-25)

Data: Yahoo daily, SSE Composite 1997-07 to 2026-12-24 (price only, no dividends), ASHR / FXI / MCHI / SPY dividend-adjusted.
IS through 2014, OOS 2015+. Scripts: `experiments/sse_patterns.py`, `experiments/sse_turn_of_month.py`.

## Verdict

- **Buy and hold was poor:** 2015+ SSE +0.9%/yr, ASHR +1.1%, FXI +0.2%, MCHI +1.4%, SPY +12.7%. SSE max drawdown -72%.
- **Trend rules: refuted OOS.** 16 rules. Close > MA50 made +14.7%/yr (Sharpe 0.91) IS, +2.1% (0.22) OOS; no rule has an OOS timing
  p-value below 0.15 (best of 16: IS p 0.04, OOS p 0.57). On ASHR, FXI and MCHI the trend rules shown all trail holding.
- **Turn of the month: survives, paper candidate.** Hold only the last session and the first 3 of each month (window -1+3).
- Lunar New Year: 5 sessions after, +1.7% IS / +1.3% OOS, up ~75% in both; 20 after +2.1% / +2.5%. n 17 / 12, overlaps February. Weak evidence.
- Dip buying, RSI2, big-day follow-through, distance from high, volume surges: nothing with |t| > 1 OOS.
- Overnight vs day: index loses overnight (-8.9 bp/day OOS) and gains open to close (+10.1). Not testable as an ASHR trade here:
  the Shanghai session falls inside ASHR's overnight gap.
- ASHR after a Shanghai day > +2%: +33 bp open to close in 2015-16, +11 bp in 2017+ (n 63), about the size of costs.

## Turn of the month, window -1+3, 5 bp per side

| | in minus out | CAGR | Sharpe | Max DD | mean / median trade | ex-top 5% | hold CAGR |
|---|---|---|---|---|---|---|---|
| SSE to 2014 | t 3.3 | +8.2% | 0.76 | -26% | +0.68 / +0.96% | +0.32% | +6.1% |
| SSE 2015+ | t 2.5 | +5.2% | 0.57 | -19% | +0.44 / +0.50% | +0.15% | +1.1% |
| **ASHR 2015+** | t 2.8 | **+8.1%** | **0.74** | **-14%** | +0.70 / +0.55% | +0.28% | +1.7% |
| FXI 2015+ | t 1.3 | +2.7% | 0.29 | -19% | +0.28 / -0.22% | -0.12% | 0.0% |
| MCHI 2015+ | t 1.5 | +3.7% | 0.37 | -19% | +0.36 / -0.10% | -0.04% | +1.4% |

- Positive in-minus-out in all 6 eras and all 20 neighbouring windows, both halves.
- Best of 20 windows after shuffling within months: p 0.006 IS, 0.073 OOS.
- ASHR minus SPY inside the window: +13.7 bp/day vs -7.3 outside (t 2.8), so not just a world turn-of-month effect.
- FXI and MCHI (Hong Kong / offshore names) do not carry it: medians are negative.

## Limits

- About 40 rule families/variants were looked at before this one; OOS p 0.073 covers only the window choice, not that search.
- ASHR OOS is the same period and effect as SSE OOS, not independent confirmation. ASHR wins 57% of trades.
- -1+3 was the best IS window and also a known one in the literature; IS/OOS split was fixed beforehand, but no live data yet.
- Cash earns 0 (invested ~19% of days). ETF closes assumed as fills. ASHR holds CSI 300, not the SSE Composite.
