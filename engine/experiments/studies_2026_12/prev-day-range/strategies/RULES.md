# Rules, written before any strategy result was seen (Dec 28, 2026)

Score = Sharpe of daily returns over the T-bill rate. Winner = best Sharpe on the TUNE years only; one per family.
Held-back years are looked at once. Benchmark = QQQ total return, same dates.

| Family | Variants | Tune | Held back |
|---|---|---|---|
| Daily breakout: buy close > prior N-day high, exit close < prior M-day low; N, M in 1,2,3,5,10,20 | 36 | 2000-2013 | 2014-2026 |
| Daily dip: buy close < prior N-day low (1,2,3,5,10), exit on close > prior day's high or after 5 days, with or without close > 200-day average | 20 | same | same |
| Daily defensive hold: own QQQ, leave when close < prior N-day low and < 200-day average, return when close > prior N-day high | 6 | same | same |
| Intraday, decide at 10:00..14:30, out at the close: 5 rules on breakout state | 30 | 2016-2020 | 2021-Oct 2026 |
| Intraday overlay: own QQQ, step out from T to the close if below the prior low | 6 | same | same |
| Cash-secured puts, 7 or 30 days, 16 or 30 delta or strike at/below the prior day's low, sold always / after a close below the prior low / above the prior high / inside | 24 | Mar 2011-2018 | 2019-Dec 2025 |

Daily signals trade at the NEXT open. Puts are sold on the NEXT day's end-of-day bid, held to expiry, one at a time, marked daily at mid.
Costs: 0.02% per side on shares; $0.65 per option contract plus the bid/ask. No leverage or margin. Idle cash earns T-bills.
The daily winners are also run unchanged on SPY, IWM and DIA.
Caveat: the 2016-2026 checkpoint table had already been seen before the intraday rules were written.
