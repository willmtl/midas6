# Buy bonds while they are cheap? (10-year Treasury value timing, 1962-2026)

Script: `engine/experiments/bond_value.py`; full output `bond_value.txt`.

## Question
With the 10-year at 5.02% and the 10-year real yield at 2.87% (2026-12-21), are bonds "cheap" enough that holding them
beats T-bills from here, and does buying when yields look high pay historically?

## Data and method
- FRED CSVs on disk: DGS10 (1962+), DTB3, CPIAUCSL (lagged one month for release), DFII10 (2003+).
- Synthetic constant-maturity 10y total return from DGS10: carry + par-bond duration and convexity on the daily yield
  change. Check: daily corr with IEF price return 0.955 (n 4,985).
- Four "cheap" signals, month-end: 10y minus its 5y mean (level_vs_5y), 10y minus trailing CPI inflation (real_expost),
  10y minus 3m bill (term_spread), real yield minus its 10y mean (real_vs_10y).
- Tests: forward 12m excess over bills by quintile (overlapping, full-sample cut points = look-ahead, shown as a
  diagnostic only); a point-in-time switch (hold the 10y next month when the signal is in the top 40% of its trailing
  10 years, else bills); calendar years after the 10y ended >= 1pp above its 5y mean. IS 1962-1999, OOS 2000-2026.

## Result
- Quintiles: real_expost and term_spread Q5 (cheapest) give +7.4% median 12m excess OOS (win 90% / 89%), Q1 negative.
  But cut points use the whole sample, and Q5 OOS is mostly two episodes (2000-01, 2007-08 into the 2008 rally).
  level_vs_5y, the plain "yields are high vs recent years" signal, has no tail edge: Q5 -0.2% IS, -0.3% OOS.
- Point-in-time switch (CAGR / Sharpe on excess over bills / max DD):
  - OOS 2000-26: always 10y 3.71 / 0.26 / -26.2; term_spread 3.40 / 0.30 / -10.2; real_vs_10y 2.71 / 0.18;
    level_vs_5y 2.90 / 0.21; real_expost 1.81 / -0.03.
  - 2010-26: always 10y 2.08 / 0.11 / -26.2; term_spread 2.47 / 0.30 / -5.0 (on 19% of months, ex-6-best 1.22 vs
    bills 1.36); real_vs_10y 2.40 / 0.21; level_vs_5y 1.47; real_expost 1.46.
  - IS all four switches lower drawdown, CAGR edge 0.3-0.8pp over always 10y; it does not carry OOS except term_spread.
- Years after "10y >= 1pp above its 5y mean": 1968 -3.1, 1969 -11.5, 1970 +11.2, 1979 -7.8, 1980 -11.9, 1981 -8.5,
  1982 +25.7, 2023 -1.3, 2024 -6.3, 2025 +3.4 (% excess). 3 of 10 positive; the wins are the 1970 and 1982 turns.
  High yields kept rising more often than they reverted.
- Now: level_vs_5y +1.01pp (82nd pct since 1966), real_expost +1.30pp (37th pct since 1962), term_spread +0.76pp
  (34th pct), real_vs_10y 86th pct. Cheap vs the last 15 years, ordinary vs 1962-2026. Curve is flat, so carry over
  bills is thin.

## Verdict: refuted as a timing edge
"Yields are high, buy bonds" did not beat holding the 10y or bills out of sample. The only signal with an OOS edge is
term_spread (steep curve = buy), and today's curve is in its 34th percentile: no buy signal. Earlier test
(`RESEARCH_LOG` 2026-12-13, non-QQQ sleeve) already showed TLT/IEF next to the wheel cut CAGR 4-13 pts for a small
drawdown gain. Keep idle cash in bills / IBKR cash. Revisit if the 10y-3m spread moves into its top 40% of the
trailing 10 years.
