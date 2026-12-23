# Restart after a major strike ends (List 9 #8): too few events; suppliers show no follow-through

Script `engine/experiments/list9/strike_end.py`, output `strike_end.txt`, rows `strike_end_rows.csv`.

**Setup.** Strike ends hand-listed from public reporting (verify before reuse): the first session after the ratification
result was public. Events: UAW-GM 2019, UAW-Deere 2021, UAW-Ford/Stellantis/GM 2023, Kellogg 2021, IAM-Boeing 2024.
Boeing 2008 falls outside our bars (2015+). Supplier lists: auto (LEA BWA APTV AXL ADNT MGA), ag (AGCO CNH), aero (SPR
HXL HWM DCO ATRO). Minus SPY, entry at the next open. One row per producer and one per strike for suppliers (basket mean).

| | n | jump day | 5d median | 21d median | 63d median, win |
|---|---|---|---|---|---|
| producers | 7 | median +0.2% (no first jump) | +0.5% | +5.1% | +11.3%, 6/7 |
| supplier baskets | 4 | | -1.3% | -2.6% | -4.9%, 2/4 |

- Producers drifted up over 63 sessions (GM 2023 +13%, STLA +17%, BA 2024 +17%, DE +11%). But 3 of the 7 are the same
  UAW 2023 strike in one late-2023 rally, and GM 2019 went -18%. Only 1 event (BA 2024) is OOS.
- The ratification itself barely moves the stock: the end is anticipated (tentative deals come 1-3 weeks earlier).
  So the measured "restart" is not a jump-then-follow-through pattern.
- Suppliers: no follow-through. Every basket was flat or down at 21d (aero suppliers after Boeing: -3% to -21%), even
  though restarting production is supposed to help them most.

**Verdict: too few events (7 producers, 1 OOS); supplier call spreads refuted on 4 strikes; producer drift unproven.**
Options were not priced: n is far below what a repricing test needs, and 15:50 chains for 2019-2021 auto names would
cost ThetaData time for 4 independent events. **Unblocks:** a longer event list (BLS major work-stoppage file, 1,000+
workers, from 2000, matched to listed employers) and bars before 2015, giving n >= 20 producer events.
