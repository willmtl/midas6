# Investor-day revisions to multi-year targets (List 10 #10) — BLOCKED

## Idea
Extract changes to comparable revenue or margin targets from investor-day presentations, then test debit spreads after the event. Compare with investor days where targets were reiterated.

## Why blocked
- The target extraction does not exist. The targets are in slide decks (8-K Ex-99.1 PDFs/PPTs) or webcasts, not in structured data. Comparability ("FY27 adj. op margin 22-24%" vs the prior "FY26 20%+") needs per-company reading: an LLM extraction pass with hand checks.
- Event list: Polygon news titles with "investor day" / "capital markets day" give dates (~100-200/yr). But at 4 events per batch it is impossible to label raised / cut / reiterated without the extraction.
- Not attempted: the move on investor day itself is already a known small effect. The spread test needs the labels first.

## What unblocks it
1. Pull investor-day 8-Ks from EDGAR full-text search ("investor day" in 8-K items 7.01/8.01, 2015+).
2. Extract the targets from the Ex-99 exhibits with an LLM. Label each as raised / cut / reiterated / new against the previous target from the prior event or 10-K.
3. Test the share move days 1..21 after the event (raised vs reiterated, matched on the day-0 move), IS/OOS. Options only if that holds and the result is not driven by the top events.
