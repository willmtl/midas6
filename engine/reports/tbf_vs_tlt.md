# TBF call spread vs TLT put spread (List 12, idea 89)

## Idea
If both have executable quotes, match the initial rate exposure of a TBF (-1x 20+yr Treasury) call spread and a TLT put spread, and compare multi-day payoffs after costs.

## Status: blocked (not run)
- `chain_eod/TLT` is on disk; no TBF chain. TBF options exist but trade thinly; fetching TBF history from ThetaData (`data.chain_eod("TBF", y)`) was not done: this fork could not run Python (no pandas in its container, no `deck-stack exec` mount for its worktree).
- Structural prior: TBF resets daily to -1x, so over multi-day holds it loses to a short TLT in volatile, trendless rates (volatility drag) and gains slightly in steady trends. Its options price that path dependence plus a wider spread on a ~$20 underlying (more fee per dollar of exposure).

## What would unblock it
- Fetch TBF `chain_eod` 2020-2026 (one ThetaData session, THREADS=1). First check the quoted spread and OI: if the median ATM bid-ask is over ~10% of mid, stop there (verdict: TLT puts dominate on cost). Otherwise run both on a rate-rise trigger (10y +25bp over 10 sessions) at matched DV01, ask in / bid out.

## Partial result
None.
