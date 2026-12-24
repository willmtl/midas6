# hindenburg: Hindenburg Omen clusters (video T0b8Gard-us)

Claim (StockCharts, Dave Keller): confirmed Hindenburg Omens, and clusters of them, mark major S&P 500 peaks ("5 of 6 clusters since 2010"). The video says 2026 has several.

Data:
- Whole-market Polygon grouped days, 2017-12 to 2026-12, about 2,800 issues: common stocks + ETFs, close >= $3, volume >= 100k.
- Daily highs and lows over the prior 252 sessions.
- A ticker is void for 252 sessions after any ±60% day (unadjusted splits).

Rules:
- Signal day: NH and NL both >= 2.2% of issues, NH <= 2×NL, SPY above its close 50 sessions earlier, McClellan (19/39 EMA of the net-advance ratio) < 0.
- Confirmed: a second signal within 36 sessions.

Numbers: `hindenburg.txt`. There are 104 signal days, 88 confirmed days and 17 independent episodes (first confirmation per 60 sessions).

| | 20d | 60d | 120d | median dd60 | P(dd60 <= -10%) |
|---|---|---|---|---|---|
| SPY all days | +1.07 | +3.17 | +6.33 | -2.93 | 14% |
| SPY confirmed days (n 86) | -0.67 | -0.44 | +1.68 | -4.42 | 21% |
| QQQ all days | +1.57 | +4.65 | +9.30 | -4.21 | 21% |
| QQQ confirmed days | -0.99 | -1.03 | +2.16 | -7.31 | 38% |

- **Day-level, it looks like a warning. Episode-level, it mostly isn't.**
  - Over the 17 episodes, SPY's 60-day return is +0.54% mean and +1.97% median, with 7 of 17 negative.
  - Only 2 episodes saw a drawdown of 10% or more: 2020-01-30 (-32%) and 2022-04-06 (-18%).
  - Without the 2 worst episodes, the mean 60-day return is +2.4%, close to the base rate.
- The confirmed-day averages are carried by the 2020 and 2022 clusters.
- **"Clusters mark major peaks" fails.** Episodes on 2019-08, 2023-05, 2024-05, 2024-09, 2025-08 and 2026-02 were followed by 60-day SPY gains of +5 to +10%.
- 2026 had episodes on 02-05 (+6.0% over 60d), 05-13 (+4.1%) and 09-15 (-4.3%, dd -8.9%).
- Signals are frequent in this breadth universe (2024: 19 signal days), as Keller notes about the post-2010 market.

**Verdict:** refuted as a top signal. It is a mild risk-off tilt driven by 2 of 17 episodes, and going defensive on it would have cost about 3% of SPY over 60 days in most episodes. It adds nothing for the wheel beyond existing drawdown/VIX handling. Not adopted.

Caveats:
- This is a 2017+ all-US breadth universe, not NYSE issues, so the counts differ from StockCharts' $HINDENBURG.
- There are only 9 years and 17 episodes.
