# Chinese small caps over Lunar New Year (2026-12-25)

Script: `experiments/sse_lunar_new_year.py`. Data: Yahoo (SSE Composite 1997+, US ETFs), Eastmoney (CSI 300 / 500 / 1000, 2005+, price only).
L = last Shanghai session before the holiday, F = first after. Main window: close of L-3 to close of F+4 (8 sessions). ETFs net of 10 bp.

## Verdict: real on the indexes, strongest in small caps; tradable candidate is ASHS, thin and small-sample

| L-3 -> F+4 | to 2014 | 2015+ |
|---|---|---|
| SSE Composite (1998+) | +3.36%, 13/17 up | +2.38%, 11/12 |
| CSI 300 large (2005+) | +4.03%, 8/10 | +1.45%, 9/12 |
| CSI 500 small | +6.44%, 10/10 | +5.03%, 11/12 |
| CSI 1000 smaller | +7.30%, 10/10 | +5.76%, 10/12 |
| CSI 500 minus CSI 300 | +2.42%, 9/10 | +3.58%, 12/12 (t 6.4) |
| **ASHS (CSI 500 ETF)** | - | **+4.85%, 10/12**, median +4.82%, less best 2 +2.99% |
| ASHR (CSI 300 ETF) | - | +1.04%, 8/12, less best 2 -0.32% |
| FXI / MCHI | - | +0.86% 6/12 / +1.29% 7/12 |

- Order of discovery: SSE window, then ASHS 2015+, then the 2005-14 CSI 500 test, which had not been looked at. CSI 500 vs a random window
  of the same length and year: p 0.0009 (2005-14), 0.0006 (2015+). CSI 500 minus CSI 300: p 0.006 / < 0.0001.
- The small-minus-large part comes after the last pre-holiday close (L -> F+4: 10/10 and 11/12), not before it.
- SSE Composite, best of 35 windows: p 0.006 all years, 0.21 for 2015+ alone. SSE L -> F+4 overlaps turn-of-month days (2.2 of 5 on average).
- ASHS by year 2015-26 %: +8 +11 +2 +9 +7 -8 +5 -1 +2 +17 +3 +5. ASHS vs random window p 0.015. ASHS minus SPY +3.06% (t 1.8).
- ASHS minus ASHR: 12/12 years, mean +3.81%.

## Limits

- One trade a year: 22 holidays for CSI 500, 12 for ASHS. The window was picked from a grid. 2020 (Covid) lost 8%.
- ASHS trades about $170k/day (median, last 60 sessions). Spread not measured, 10 bp is probably too low; use limit orders.
- CSI 500 / 1000 history before their launch (2007 / 2014) is back-calculated by the index provider.
- 2027 closure Feb 5 and Feb 8-12, reopening Feb 15, is from third-party calendars; SSE notice not confirmed. That gives
  L-3 = Feb 1, F+4 = Feb 19.

## Next trade: Lunar New Year 2027 (Saturday, Feb 6)

Small position or paper trade. Limit orders. Overlaps the ASHR turn-of-month window (`sse_patterns.md`), so not an independent bet.

| Date (2027) | What happens |
|---|---|
| **Mon, Feb 1** | **Buy ASHS at the US close** (L-3) |
| Thu, Feb 4 | Shanghai's last session before the holiday (L) |
| Feb 5-14 | Shanghai closed, US markets open |
| Sat, Feb 6 | Chinese New Year |
| Mon, Feb 15 | Shanghai reopens (F); US closed, Presidents' Day |
| **Fri, Feb 19** | **Sell ASHS at the US close** (F+4) |

To do before the trade:
- [ ] January: confirm the closure dates in the SSE's official notice; if they shift, recount L-3 and F+4.
- [ ] Measure the live ASHS bid-ask spread; the backtest assumed 10 bp round trip.

Date sources (third-party): https://markethours.io/market-holidays/sse/2027, https://github.com/gerrymanoim/exchange_calendars/pull/677
