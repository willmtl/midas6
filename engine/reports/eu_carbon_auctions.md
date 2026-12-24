# EU carbon auctions (list 8 #3): BLOCKED

Idea: EEX EUA primary auctions (cover ratio, clearing price vs secondary) as a signal for EUA price / carbon ETF (KRBN, KEUA) options.

## What was tried
- EEX auctions page https://www.eex.com/en/markets/environmentals/eu-ets1-eu-ets2-auctions/eu-ets1-auctions is reachable,
  but it only links auction *calendar* xlsx files. No per-auction results history (clearing price, cover ratio, bid volume) found.
- Repo cache: no KRBN / KEUA bars or option chains; no EUA futures or options (ICE Endex) data anywhere on disk (DATA.md).
- ThetaData Standard covers US equity options only: KRBN options exist but are thin (wide quotes, few strikes); EUA options are ICE, not covered.

## Why blocked
No auction-results time series, and no tradable carbon options data. The share/ETF effect test can't run without the
auction results.

## What unblocks it
1. EEX auction results history (yearly "Auction Results" xlsx from EEX's download area / transparency platform, or the
   EU Commission's auction reports): date, clearing price, cover ratio, volume.
2. Then test KRBN/KEUA daily returns after low-cover / below-secondary clearing auctions, IS 2020-23 and OOS 2024+, per event.
3. Options only if it holds: KRBN chains via ThetaData (expect wide spreads), or ICE EUA futures options (paid ICE data).

No partial result.
