# Raising the win rate of the P/E z + RSI swing to 90% (2026-12-25)

Scripts: `experiments/pe_z_rsi_filters.py` (20 filters), `experiments/pe_z_ohlc_fetch.py`, `experiments/pe_z_winrate.py` (target x filter x second buy, 256 settings).
Max 30 calendar days, real intraday highs / lows, 15 bp a side, S&P 500 members 2013-2026. Win = net profit > 0.

## Verdict: 90% reached in the backtest in both halves; about 10 points come from the signal, the rest from the exit. Paper trade only

**Rule:** P/E z <= -2 at month-end; within 63 sessions RSI(14) closes back above 30; on that day the stock has made a 1-year low within 10 sessions and its 60-day
volatility is >= 35%. Buy half at the next close. If it trades 8% lower, buy the second half. Limit sell at +4% over the average price. Else out at the close on day 30.

| Exit (same 77 entries, 41 months) | win: all (to 2019 / 2020+) | mean | vs SPY | worst closed |
|---|---|---|---|---|
| hold to day 30, one buy | 75% (77 / 75) | +7.1% | +4.3% | -28% |
| +10%, second buy | 84% (86 / 84) | +5.9% | +4.1% | -24% |
| +5%, second buy | 91% (86 / 93) | +3.5% | +2.4% | -13% |
| **+4%, second buy** | **94% (91 / 95)** | +3.0% | +2.0% | -13% |
| +3%, second buy | 95% (91 / 96) | +2.4% | +1.3% | -13% |
| +2%, second buy | 100% (100 / 100) | +1.9% | +1.0% | +2% |

- **Ordinary stocks** of the same volatility on the same dates with the same exit (+5%, second buy): 81% win, +2.5%, vs SPY +1.1%, worst -49%. (+2%: 92%, +1.0%, worst -49%.)
- **The cost:** the +4% target gives up more than half of the profit per trade (+3.0% vs +7.1%).
- **Hidden risk:** a position was down 40% on paper before recovering, and ordinary stocks lost up to 49% with this exit. A loss that size has not yet closed in 77 trades; it will at some point.
  95% range for the win rate at +5%: 82-96%.
- Means are per dollar bought; trades that never dip use only half of the planned money.
- Neighbours (+5%, z -2.25..-2.75, volatility 30-40%, second buy at -6..-10%): 82-94%.

## Filters (30-day hold, gap yes minus no positive in both halves on z <= -2.5 and z <= -2)

- Help: fresh 1-year low (+5.1 vs -0.6%), > 30% off the high (+5.8 vs +0.8%), fell > 10% in 10 sessions (+6.4 vs +2.5%), volatility >= 35% (+6.8 vs +1.4%).
- Hurt: up over one year, EPS up over 12 months (small no-group). No help: SPY trend, VIX, sector strength, bounce size, one-off-proof P/E.
- Largest filter |t| 3.2 of 20, p 0.07 after shuffling: suggestive, not proven.

## Limits

- Filters were chosen using both halves, so 2020+ is not a clean test. About 5 trades a year. Failed companies missing (`pe_zscore.md`), which matters most for a rule
  with no stop that buys more on the way down.
- 2026-12-24: no live signal. NFLX (signal 2026-11-23) missed on volatility, 34%.
