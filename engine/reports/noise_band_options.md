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

## Other deltas and expiries (user follow-up, 2026-12-25)

The script now tries put delta 0.3 / 0.4 / 0.5 (at the money) / 0.6 / 0.7 / 0.8 and expiries 0DTE, 1-3 days, 5-9 days (nearest cached chain in the range); `noise_band_options.txt`. Short side, sum without the 5 best trades, puts at 0.68 of the spread (at mid in brackets), shares on the same trades:

| expiry | n (2024+) | shares | delta 0.3 | 0.4 | 0.5 | 0.6 | 0.7 | 0.8 | 2024+ best put vs shares |
|---|---|---|---|---|---|---|---|---|---|
| 0DTE | 155 (16) | +2 to +4% | -30.8% | -23.3% | -12.2% | -11.1% | -7.0% (-1.7%) | -8.2% | -2.7% vs -2.1% |
| 1-3 DTE | 248 (33) | +11.9% | -8.2% | -5.4% | -2.6% | -1.7% (+5.1%) | -1.9% | -3.0% | -4.1% vs -3.1% |
| 5-9 DTE | 430 (197) | +27.1% | -3.0% | +3.3% | +5.4% (+24.7%) | +0.9% | -6.5% | -13.8% | -4.3% vs +4.6% |

- No delta or expiry gets close to the share short at realistic fills. Best: 5-9 days at the money, +5.4% vs +27.1% for shares, and negative in 2024+ (-4.3% vs +4.6%).
- At mid fills the weekly puts nearly match shares (+24.7%): the loss is the spread, about 1% of the option price, paid twice per trade. Same-day puts lose even at mid (time decay).
- Typical trade (median): shares -5 bp, best puts -12 to -13 bp.
- Verdict unchanged: puts do not replace the short. Inverse ETF (PSQ / SQQQ) bought intraday is the untested alternative.
