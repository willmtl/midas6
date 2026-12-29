# Iterating on gamma strategies: rules fixed before the first run (2026-12-28)

- Choose on May 2012 to Dec 2018. Judge on Jan 2019 to Dec 12, 2025. Share-timing variants also get 2026 (no option data for 2026).
- The later years are not fully unseen: earlier studies already showed how gamma behaved in them.
- No leverage or margin in the put and share families. Condors risk 5% of equity per trade (these need margin approval).
- Families: puts only; puts when a condition holds and shares otherwise; share timing; filtered condors. Every variant tried is counted.
- Costs: sell at bid, $0.65 per contract; shares 2 bp per unit traded. Idle cash and put collateral earn the 3-month T-bill rate.
- Puts opened weekly at the last close, held to expiry, marked daily at mid. Signals use the previous day's gamma and VIX.
- Sharpe is on daily returns above T-bills. Benchmarks: SPY and QQQ with dividends.
- Picks, by 2012 to 2018 Sharpe: best overall, best that also beat SPY's CAGR in 2012 to 2018, and best in each family.
- "Works" means: in 2019 to 2025 a pick beats SPY's Sharpe AND the same variant without the gamma signal.
- Correction after the first run: in the "puts, else shares" family, capital not backing a put was wrongly left in cash on weeks with no listed trade. It now sits in shares.
