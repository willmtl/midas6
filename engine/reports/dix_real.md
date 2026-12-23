# dix_real: SqueezeMetrics DIX, the real series (video dGsAdXFUzIY, Option Omega)

Claim: a high DIX (dark-pool short-volume share; market makers selling into off-exchange buyers) means SPY rises over the next days to months. Earlier we only tested a proxy (RESEARCH_LOG "SqueezeMetrics DIX idea": no edge). This test uses the free squeezemetrics.com DIX.csv (2011-05 to 2026-12-22), cached as `engine/.cache/squeeze/DIX_20261223.csv`.

Method:
- DIX is ranked against its own trailing 252 days, because the level drifts up over the years.
- SPY forward 5- and 20-day returns by quintile, per era.
- A book: hold SPY for 20 days after a top-quintile day, else cash, 2 bp. Price only.

Numbers: `dix_real.txt`.

- **5-day horizon:** no pattern. Q1 (low DIX) is as good as or better than Q5 in 20-23 and 24+.
- **20-day horizon:** a mild tilt. Q5 averages +1.40% vs +1.00% over all days, and it is the best quintile in 12-13, 14-19 and 24+. In 20-23 it is only at the average (+1.00% vs +0.93%, 59% up vs 66% for Q1, and Q1 is better).
  - The windows overlap, so the effective sample is about 1/20 of the days.
- **Book:** trails buy and hold in every era. 20-23: 5.5% vs 10.3%. 24+: 13.0% vs 15.5%. Without the 10 best days it is -7.6% in 20-23. Being out 20-30% of the time loses more than the tilt earns.

**Verdict:** refuted as a timing switch. The 20-day high-DIX tilt is too weak and era-dependent to gate the wheel. It agrees with the proxy result.

Caveat: we don't know exactly when SqueezeMetrics posts each day's value. It is taken as known at the same day's close, which is optimistic, and it still fails.
