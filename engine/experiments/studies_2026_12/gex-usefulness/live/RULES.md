# Gamma as a filter on the live QQQ wheel's calls: rules fixed before the first run (2026-12-29)
- Data: QQQ end-of-day chains, March 2012 to Dec 2025, cash at zero interest. Fills at mid (as the live rule quotes) and at bid (stress).
- Simplified live wheel: 0.20-delta ~7-day put when flat; when assigned, 0.50-delta ~7-day call on down+intra days
  (close < EMA50, residual score < 0, close < open; previous close decides). Held to expiry. No earnings skip and no roll: compare variants, not levels.
- Gamma: QQQ dealer gamma from the same chains (60 days or less, calls minus puts) by sign, and SqueezeMetrics S&P 500 percentile below 1/3. Both from the previous day.
- Variants: no call when gamma low / no call when gamma high / 0.30-delta call when gamma low / 0.30-delta when gamma high, for each gamma measure (8).
- Add it only if Sharpe improves by at least 0.05 in both 2012 to 2019 and 2020 to 2025, at mid and at bid.
- Added after the first run: random-skip comparison, because one variant passed while changing only 17 of 291 signal days.

Added 2026-12-29, before running them:
- Wheel puts, same simplified wheel: for each gamma measure and each side (low, high): no put, 0.10-delta put, 0.30-delta put (12 variants).
- 4% rule: signals from the live swing_scanner.scan(), entry and exit from swing_sleeve_live.py (first close within 10 sessions at 97% of the
  signal close or lower, buy next open, sell at +20% or after 21 sessions), 5 slots, 0.2% round-trip cost, idle cash at zero. Universe is the
  scanner's fixed ST list, because the point-in-time top 100 needs the Midas6 database; survivorship flatters levels, so only compare variants.
  Skip entries when gamma is low, or when it is high, by both measures (4 variants), 2012 to 2026 (QQQ gamma to Dec 2025).
- Same bar: Sharpe up by at least 0.05 in both halves. Random-skip comparison for anything that passes.
