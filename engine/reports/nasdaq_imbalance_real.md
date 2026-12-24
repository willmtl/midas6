# Real Nasdaq closing-auction imbalance for the QQQ spread decision (List 12, idea 24)

*Blocked: needs Nasdaq NOII (Net Order Imbalance Indicator) history, which no current feed provides.*

## Idea
Test what the actual Nasdaq closing-cross imbalance adds to a QQQ spread decision beyond the afternoon price move.
The earlier test used a price proxy (RESEARCH_LOG ~line 9167).

## What was checked
- Polygon/Massive, EODHD and ThetaData keys: none carries NOII or closing-cross imbalance messages.
- QQQ itself trades on NYSE Arca's closing auction, not Nasdaq's cross; the Nasdaq-100 constituents' imbalances
  (published 15:50-16:00 by Nasdaq) would have to be aggregated with index weights.
- Prior proxy result: waiting from 15:55 to the close after a 15:30-15:55 drop of <= -0.25% (n 15) gained +0.9% of
  premium, t 0.34; selling at 15:55 beats the close by +2.9% of premium (t 3.7). No reason to wait.

## What would unblock it
Nasdaq TotalView-ITCH historical (NOII messages) from Nasdaq Data Link or a vendor (e.g. Databento `XNAS.ITCH`, which
includes NOII), 2019+. Aggregate constituent imbalance x price x index weight at 15:50 and 15:55, then rerun the
proxy test with the imbalance sign/size as the filter.

## Partial result
The proxy test above; it found no reason to wait for the close.
