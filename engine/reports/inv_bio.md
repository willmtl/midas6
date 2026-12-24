# Investing.com first-mention long, biotech/pharma vs non-biotech, small vs all (2026-12-24): refuted on small caps

Script: `engine/experiments/atm_bio.py inv` (events from `news_pr_burst.main("Investing.com", 1)`, the first Investing.com
article naming a ticker after 90 days without one, Polygon news 2021-09..2026-07; 2024-07..09 feed-gap events dropped
as in `inv_check.py`). activist_13d's book: buy the next open, price >= $3, dollar volume >= $1M, 10 slots, 25 bp a
side (50 bp round trip), no fee. "small" = 20d median dollar volume <= $10M (activist_13d's only size split; the
news feed has no market cap). Sector = Polygon SIC code as of the event month (2833-2836, 8731 = biotech/pharma).
Stack = "A+3D take 4x, wait" plus 0.2x of the stream's excess over bills. Output: `inv_bio.txt`. Cells are
CAGR / Sharpe / MaxDD, all 2020-03..2026-12 | IS to 2023 | OOS 2024+.

6,328 events: 246 biotech/pharma (45 small), 4,486 non-bio (476 small), 1,596 with no SIC (dropped; why they
have no SIC was not checked).

| book | alone all | IS | OOS | Sharpe w/o best 10 days | stack + 0.2x (all / IS / OOS) |
|---|---|---|---|---|---|
| stack alone | 44.9% / 2.36 / -11% | 2.53 | 2.17 | | |
| biotech all/63 | +3.8% / 0.28 / -39% | 0.00 | 0.66 | -0.13 | 2.24 / 2.36 / 2.12 |
| biotech small/21 | +0.8% / 0.15 / -25% | -0.67 | 1.10 | -0.31 | 2.31 / 2.43 / 2.17 |
| non-bio all/63 | +11.5% / 0.60 / -44% | 0.24 | 1.26 | 0.11 | 2.32 / 2.42 / 2.21 |
| non-bio small/21 | -7.4% / -0.36 / -45% | -0.46 | -0.21 | -0.91 | 2.16 / 2.32 / 1.96 |
| non-bio small/63 | -7.0% / -0.27 / -49% | -0.57 | 0.16 | -0.76 | 2.14 / 2.26 / 2.02 |

Small names: every small cell in both groups loses over the whole period, and none survives removing its 10 best
days. The original lead (all/63, OOS 2024+ Sharpe 1.31-1.42) lives in the larger non-bio names (OOS 1.26 here), i.e.
names already well covered, with beta 0.72 (inv_check). Biotech is 246 events, too few, and loses in IS.

Stack: no mix raises the stack (best 2.32 vs 2.36); the stream is long-beta with corr +0.10 to +0.13.

Verdict: refuted on small caps and on biotech. Nothing to add.

Caveat: prices come from the activist_13d panel, which has no bad-print mask (smallcap_signals.md found 371 fake >100% days among small caps); the dollar-volume floor and $3 price filter remove most of them.
