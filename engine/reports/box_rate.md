# SPX box spread vs IBKR margin, live rates (2026-12-26, quotes of 2026-12-24 12:50, half day)
Script `experiments/box/box_rate.py` (ThetaData SPX quotes, every 100-pt strike pair >= 500 wide within 15% of the forward).

| borrow via | rate |
|---|---|
| SPX box, Mar 2027 (85 d), mid | 4.76% (sell at bid 6.31%) |
| SPX box, Jun 2027 (175 d), mid | 4.97% (bid 5.70%) |
| SPX box, Dec 2027 (358 d), mid | 5.21% (bid 5.67%) |
| IBKR Pro margin, first $100k (BM + 1.5%) | 5.64% |
| IBKR Pro margin, $100k-1M (BM + 1.0%) | 5.14% |
| IBKR Pro margin, $1M+ (BM + 0.5%, "loans start at 4.64%") | 4.64% |
| reference: 3m / 6m / 1y T-bill, SOFR, Fed funds (FRED) | 4.34 / 4.49 / 4.52, 4.19, 4.14 |

IBKR: benchmark = Fed funds 4.14 (site headline: cash 3.64% = BM - 0.5, loans from 4.64%); tier table loads by JavaScript, tiers
derived from IBKR's published BM + spread schedule. Box rates are annual compounding, at mid; a combo limit near mid is assumed.

Verdict: a short box beats IBKR margin only on the first $100k tier, by about 0.9 pt (3-month box) to 0.4 pt (1-year box). Against the
$100k-1M tier it saves 0.4 pt at 3 months and nothing at 1 year; above $1M IBKR is cheaper. Box rates sit 0.4-0.7 pt over bills today
(year-end funding, half-day quotes): recheck on a normal day before acting.
