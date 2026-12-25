# Noise-band momentum with options instead of a share short (2026-12-25)

Script `engine/experiments/noise_band_options.py`, output `noise_band_options.txt`, trades `noise_band_options_trades.csv`.
Paper rule (hourly, skip the day after a big prior-day move). Each short trade replaced by buying a 0DTE QQQ put near delta -0.5, sized to the same delta notional; long trades also tried with calls. Cached 0DTE 5-minute chains: 340 trades on 281 days, mostly 2020-23 (only 17 trades a side in 2024+). Median spread 2.1% of the option mid.

Per trade, bp of the share notional (puts at 0.68 of the spread, calendar_fill_prints.md):

| | n | shares mean / median | sum without top 5 | puts or calls mean / median | sum without top 5 |
|---|---|---|---|---|---|
| short side, puts | 173 | +6.9 / -5.4 | +2.2% | -1.1 / -19.0 | -15.4% |
| long side, calls | 167 | +18.8 / +8.1 | +21.6% | +19.9 / -7.0 | +18.8% |

Same days: shares both sides +43.4%; long shares + puts +29.4%; long shares only +31.4%.

## Verdict
- Puts do not replace the short: the typical put trade loses -19 bp vs -5 bp for the share short, and -15.4% without the 5 best trades vs +2.2%. Same-day time decay plus the spread eat the edge; long shares + puts earn less than long shares alone. Holds at mid fills too (-10.9% without top 5).
- Calls on the long side match shares on the mean but have a worse median: no reason to switch.
- Not tested, cheaper way without a short sale: buy an inverse ETF intraday (PSQ 1x, or SQQQ 3x at a third of the notional). Over a few hours inside one day the daily reset does not matter, it is a plain long position (no borrow), cost is the ETF's spread.
- 2024+ option coverage is thin (17 trades a side), so the verdict rests mostly on 2020-23.
