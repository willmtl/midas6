# IEF / TLT after a Treasury auction surprise: no continuation or reversal (2026-12-23)

Script `engine/experiments/ief_auction_surprise.py`, full output `ief_auction_surprise.txt`.
Auction results from fiscaldata auctions_query (`engine/.cache/treasury/auctions_full.json`: high yield, bid-to-cover, dealer takedown),
coupon Notes/Bonds, no TIPS. Polygon 5m bars 2017-01+ (older days refused). Results are public at 13:00 ET.
Surprise = the first move 13:00->13:05 or 13:00->13:30, or the auction's own stats vs the trailing 6 auctions of the same term
(bid-to-cover, dealer share). Follow-through is signed in the surprise's direction (+ = continues): 13:30->16:00, close->d+1, close->d+3
(daily total return). Placebo = the same windows on 400 random non-auction days. IS 2017-23, OOS 2024+.

## Results (top third |surprise|, n 40 per 10y/30y set, 254 for all coupon auctions -> IEF)
- The surprise is real and priced fast. The auction stats predict 13:00->13:30: 10y bid-to-cover +9.4 bp, t 7.8, 88% win; 30y +30.6 bp, t 6.8.
  That move is over before anyone can act on it.
- After 13:30 there is no follow-through, either as continuation or reversal:
  - 10y -> IEF, first 30 min move, 13:30->16:00: -3.6 bp t -1.1 (IS -7.2, OOS +8.6, sign flips). close->d+1 -5.5 bp t -0.6.
  - 30y -> TLT, 13:30->16:00: +7.9 bp t 0.7 (IS +10.1, OOS -7.2, n 5). close->d+1 -8.8 t -0.6. The TLT placebo has a similar
    -23 bp t -2.0 on d+1, so this is not auction-specific.
  - all coupon auctions -> IEF: 13:30->16:00 -0.5 bp t -0.5; d+1 -3.7 t -1.3; d+3 -1.2.
  - Auction-stat surprise after 13:30: |t| <= 1.3 everywhere except all->IEF bid-to-cover d+3 -8.4 bp t -1.9 (one of ~30 cells; the placebo is just as noisy).
- No effect beats the placebo, and none keeps its sign in both IS and OOS. No ETF effect, so no IEF debit spread was priced (ThetaData not used).

Verdict: refuted. Treasury auction surprises are priced within 30 minutes, and IEF/TLT show no tradable continuation or reversal after that.
