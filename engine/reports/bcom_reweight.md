# Commodity index reweight (List 9 #10): blocked on BCOM weights; prior-year-winner proxy shows no reweight selling

Script `engine/experiments/list9/bcom_reweight.py`, output `bcom_reweight.txt`.

**Blocked part.** The idea compares BCOM's published target weights (an annual press release and PDF, usually in
October/November) with the pre-implementation weights, which are the drifted weights just before the January roll.
Bloomberg's pre-roll weights and the commodities' daily index weights are not free, and we have no archive of the
target-weight PDFs. Volume-relative sizing also needs the futures' volume and open interest (not in our data; only
ETF bars). **Unblocks:** archive the yearly BCOM target-weight PDFs (and S&P GSCI's) plus an estimate of drifted weights
from front-month futures prices, and get futures volume/OI (CME data, or CFTC COT as a weekly proxy).

**Proxy test.** Weights drift with price, so the components that rose most the year before should be over target and
sold over the January roll (business days 6-10). Eleven commodity ETFs (GLD SLV USO BNO UGA UNG CORN WEAT SOYB CPER
CANE), split-adjusted (UNG's 2024 reverse split is missing from the bars). Prior-year return vs the equal-weight
basket; terciles each year; 121 component-years 2014-2026 (11 years with enough components).

| window | winner - loser, median per year | years negative | IS / OOS |
|---|---|---|---|
| pre (BD1-5) | +2.2% | 36% | +1.7% / +3.3% |
| roll (BD6-10) | +0.7% | 36% | +0.4% / +3.6% |
| after (BD11-20) | -0.1% | 55% | -1.4% / +0.8% |

- The hypothesis wants winner - loser to be negative in the roll window. Instead it is positive in 7 of 11 years and in
  each OOS year but 2025 (2024 +3.5%, 2026 +9.0%). Early-January commodity momentum swamps any rebalance selling.
- No "priced before" signature either: the pre-window isn't a reversal of the roll window.
- A 2-3% weight change on a large futures market is a tiny flow compared with daily volume. ETF proxies are too blunt
  to isolate it.

**Verdict: blocked; the proxy is refuted** (no reweight-selling footprint in winners vs losers, IS or OOS). Options
were not priced.
