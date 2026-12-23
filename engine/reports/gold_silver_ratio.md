# Gold/silver ratio: buy silver when GSR > 80 (video 3ofn1qlxNQM)

Claim: gold/silver ratio > 80 means silver is cheap, so buy silver and exit when the ratio falls back below 80. The video reports
"~300,000 with a 6:1 return/drawdown".

Test: `engine/experiments/gold_silver_ratio.py`, GLD/SLV daily 2006-05 to 2026-12, with the signal acting at the next close.
The GSR comes from GLD/SLV closes scaled 10x, and it matches the known peaks: 126 on 2020-03-18 and 106 in 2025-04. Today it is 88.

| book (2006-2026) | CAGR | Sharpe | maxDD | in market | CAGR without the 10 best days |
|---|---|---|---|---|---|
| A long SLV while GSR > 80 | +12.4% | 0.82 | -36% | 29% | +8.3% |
| B long SLV / short GLD while GSR > 80 | +4.9% | 0.49 | -34% | 29% | +1.8% |
| C z-score pair (252d, ±2 to 0) | -1.9% | -0.01 | -57% | 56% | -6.1% |
| SLV buy and hold | +5.0% | 0.31 | -76% | 98% | +0.6% |
| GLD buy and hold | +8.2% | 0.52 | -46% | 100% | +5.2% |

By era (book A, then B):
- 06-13: GSR > 80 on only 1% of days, so there is no sample.
- 14-19: A +6.4%; B +1.0%, and -2.9% without its 10 best days.
- 20-23: A +24.0%; B +11.0%, and -1.7% without its 10 best days.
- 24+: A +30.8%; B +5.3%, and -7.4% without its 10 best days.

Verdict: partly confirmed, as a risk filter on silver, not as a ratio edge.
- Book A does beat holding SLV: maxDD -36% vs -76%. It holds silver only in the high-GSR regimes of 2014-16 and 2018-26, which skips the 2008 and 2011-15 crashes.
- The pair test (B) isolates the ratio's own mean reversion. Without its 10 best days, B is about zero or negative in every era. Its result rests on 2020-H2 and the 2025-26 silver squeeze, so a few episodes and no steady edge.
- The z-score version (C) loses money, so short-horizon ratio reversion does not exist here.
- The rule was in the market 63% of 2024-26, so its recent CAGR is mostly silver beta.
- Not adopted: the stack has no metals sleeve, and the edge rests on 2-3 silver rallies.
