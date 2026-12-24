# Penny Interval Program changes vs near-miss strategies (refuted, no flip)

Script: `engine/experiments/pip_tick_change.py` (cached ThetaData EOD NBBO, `engine/.cache/chain_eod`, 207 tickers,
2020-2026; no new fetch). Output: `pip_tick_change.txt`.

Question: when Cboe's semiannual Penny Interval Program (PIP) list adds or drops a class, do executable option spreads
change enough to flip a strategy we rejected on fill costs?

Method:
- PIP status per ticker per half-year comes from the quotes themselves, not from Cboe's list files. A class counts as
  penny when more than 20% of quotes under $3 use non-nickel prices, and as nickel when fewer than 2% do.
- Spread measure: the median of (ask - bid) / mid for options with a mid of $0.50-3.00 and 7-45 DTE.
- Each Jan/Jul boundary compares the 40 sessions before with the 40 sessions after.
- Classes whose status changed are compared with same-boundary controls whose status did not change.

| change | n | spread before | spread after | change vs controls, median (IQR) |
|---|---|---|---|---|
| nickel -> penny | 22 | 24.5% | 18.1% | -1.9% (-7.7..+3.5) |
| penny -> nickel | 16 | 23.9% | 23.8% | -0.5% (-4.4..+3.4) |
| penny -> penny (control) | 1437 | 14.6% | 14.1% | +0.1% |
| nickel -> nickel (control) | 808 | 45.9% | 43.1% | -0.4% |

- **Effect size.** A status change moves the relative spread by about 2% of the spread at the median. It goes in the
  expected direction for additions and is nil for removals. Single cases are noisy (IQR ±4-8%).
  - Some of the large single moves are stock splits that drag the option price range across $3, not tick changes:
    GOOGL 2022H2 (66.7% -> 9.9%), AVGO 2024H2 (116% -> 17%) and SHOP 2022H2.
- **Near-miss strategies.** The strategies rejected on fills are the QQQ calendar at 15:50, the SPY/QQQ straddle and
  weekend theta, mega-cap pre-earnings straddles, and the SPY condor. They trade QQQ, SPY, IWM, GLD, TLT, AAPL, MSFT,
  NVDA, AMZN, META, NFLX and TSLA. All of these were penny in every half-year from 2020 to 2026.
  - GOOGL and AVGO show "nickel" only in pre-split halves (the split artifact above).
- **Size needed.** Those strategies need spreads 15-85% narrower (for example, the calendar breaks even at about 0.85
  of the round trip). A PIP change does not reach that size, and none of their underlyings ever changed status.

Verdict: refuted. PIP changes cannot flip any of our near-miss rejects: their underlyings never left the program, and
an addition narrows spreads by only about 2% of the spread. Caveats:
- Status is inferred from quotes, not from Cboe's published list.
- The test covers only the 207 cached tickers. It does not cover small names newly added to the program; none of our
  rejected strategies trade those.
