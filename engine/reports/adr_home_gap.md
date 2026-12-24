# ADR vs home listing gap (List 12, idea 86)

## Idea
For issuers with both listings (TSM / 2330.TW, BABA / 9988.HK, ...), align synchronized prices with the conversion ratio and FX; trade US option spreads only if the gap tends to close through the ADR.

## Status: blocked
- Synchronized prices need intraday home-market quotes during the overlap or a common snapshot. Taiwan and Hong Kong close before the US opens (no overlap); daily closes are 12-14 hours apart, so a daily "gap" is mostly the overnight news, not mispricing.
- No intraday foreign-listing data on disk; EODHD (see memory `eodhd-coverage`) gives 1m intraday for US 2020+, not for TWSE/HKEX. FX at matching timestamps is also missing (FRED `DEXTAUS` is a noon NY rate).
- Option chains: `chain_eod/BABA` is on disk; TSM is not.

## What would unblock it
- European dual listings that overlap with the US session (ASML NA / ASML, SAP GY / SAP, NVO DC / NVO), with intraday home quotes and EUR/USD at 1m during 09:30-11:30 ET. Then: measure the parity gap at the same minute and test which leg moves to close it over the next 1-5 sessions; price US spreads from `chain_eod` only if the ADR leg does most of the closing.

## Partial result
None run. Prior work shows ADR parity gaps on liquid names are a few bps and arbitraged by market makers; an option trade is unlikely to clear its spread.
