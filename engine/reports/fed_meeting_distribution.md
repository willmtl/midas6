# List 12 #47: Fed-meeting outcome distribution (two plausible outcomes vs one) and equity hedge pricing — BLOCKED

No script run.

## What the test needs
For each FOMC meeting, the market-implied probability distribution of the decision a few days before (from SOFR / fed funds futures options, or at least the futures-implied probability of a 25bp move per meeting). Split meetings into "two plausible outcomes" (e.g. 35-65% for a move) vs "one dominant" (> 85%). Then compare equity hedge pricing (QQQ/SPY put IV or a put-spread cost into the meeting, minus a matched non-meeting week) and the realized move.

## Why blocked
- Meeting-specific rates-option data (CME SOFR / fed funds options, CME FedWatch history) is not on disk and has no free history. FedWatch publishes only current probabilities.
- Fed funds futures daily settlements (to back out a single-move probability) are not available either: CME data needs a licence, and no provider in the repo (Polygon, EODHD, ThetaData options Pro, FRED) carries them.

## Partial result / prior work
The repo's date-only Fed tests found no tradable edge from meeting dates alone: FOMC-day |QQQ| move 1.39% vs 1.11% other days (t +1.8), and skipping new QQQ puts around FOMC/CPI was refuted (RESEARCH_LOG 2026-12-13, wheel ideas). The bimodality split is what those tests lack.

## Would unblock
CME DataMine fed funds / SOFR futures settlements (enough to compute per-meeting move probabilities) or Bloomberg WIRP history; SPY/QQQ 15:50 option chains around meetings are already reachable through ThetaData.
