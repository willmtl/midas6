# Lazy portfolios: 60/40, All Weather, Permanent, Golden Butterfly (video 7m3BJB_qaKw)

**What the video claimed** (SPY/VBR/TLT/SHY/GLD, 2004-11 to 2026, rebalanced each January). Ending value of $10k:
- SPY $91.5k (10.57% a year)
- 60/40 $56.4k
- Golden Butterfly $50.5k (best Sharpe, ulcer 4.4)
- Permanent $44.3k
- All Weather (30/40/15/15) $42.6k

In 2022, 60/40 lost 23.3%, All Weather 18.6% and Golden Butterfly 12.6%.

**Our test** (`engine/experiments/lazy_portfolios.py`). Polygon split-adjusted closes plus cash dividends on the ex-date, the same yearly rebalance, no costs. Output is in `lazy_portfolios.txt`.

| | End of $10k | CAGR | Max DD | Ulcer | CAGR w/o best 5% months | CAGR 2004-15 | CAGR 2016-26 |
|---|---|---|---|---|---|---|---|
| SPY | $92.7k | 10.6% | -55% | 12.2 | 4.9% | 7.2% | 14.4% |
| 60/40 | $55.9k | 8.1% | -28% | 7.1 | 4.2% | 7.9% | 8.4% |
| All Weather | $41.1k | 6.6% | -23% | 5.3 | 3.3% | 6.9% | 6.3% |
| Permanent | $42.5k | 6.8% | -18% | 4.2 | 3.7% | 6.5% | 7.1% |
| Golden Butterfly | $48.5k | 7.4% | -20% | 4.4 | 4.3% | 6.9% | 8.0% |

The 2022 results match the video: -23.4% for 60/40, -18.6% for All Weather, -12.7% for Golden Butterfly.

**Sharpe** (monthly returns, risk-free rate 0; the video's 0.43 for Golden Butterfly subtracts a flat 4%, which overstates cash because T-bills were near 0% in 2009-21):

| | 2004-26 | 2004-15 | 2016-26 |
|---|---|---|---|
| SPY | 0.76 | 0.55 | 1.01 |
| 60/40 | 0.84 | 0.92 | 0.80 |
| All Weather | 0.86 | 1.00 | 0.74 |
| Permanent | 0.93 | 0.96 | 0.90 |
| Golden Butterfly | 0.93 | 0.91 | 0.94 |

All of these are poor. None reaches 1.0 over the full period. Golden Butterfly is the most stable, at about 0.9 in both halves. All Weather and SPY swap places between the halves.

**Verdict.** The video's numbers replicate to within about 4%. The ranking is not stable across periods:
- 2004-15: every diversified mix beat SPY, and All Weather had the best Sharpe (1.00).
- 2016-26: SPY earned 14.4% a year against 6-8% for the mixes, and All Weather was the worst.

These are allocation baselines with no timing edge. They are not relevant to our options stack, so none is adopted.
