# RSI(2) dip-buy on 15 ETFs: how often it trades (2026-12-23)

Chart: `engine/reports/rsi2_dipbuy.html` (script `engine/experiments/swing_wheel/rsi2_chart.py`). Rule from long_only_streams2.py: RSI(2) < 10 above SMA200, exit close > SMA5, 1/15 per ETF. 2020-03-03 to 2026-12-21.

- 832 trades, 45-65 per ETF; per year 61 (2020 from March), 160, 59, 113, 173, 124, 142.
- In the market 49.7% of days; 1.77 ETFs held on average, max 14 at once.
- Per trade: 72.0% win, median +0.82%, p5 -3.17%, p95 +2.97%, median 3 held days.
- Growth of 1: strategy 1.52 vs SPY 2.69 (strategy is ~12% invested on average).
