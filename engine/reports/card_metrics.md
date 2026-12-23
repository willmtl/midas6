# Credit-card monthly charge-off filings as a lender signal (List 9 #6): no usable signal on COF; trust filings blocked

Script `engine/experiments/list9/card_metrics.py`, output `card_metrics.txt`, rows `card_metrics_rows.csv`.

**Blocked part.** Card master-trust 10-D filings (COMET, CCCIT, AMXCA, DCENT, SYF trust) carry monthly delinquency and
charge-off tables, but each trust's exhibit layout is different and changes over time. Parsing them takes a separate
parser per trust, which was not built. **Unblocks:** per-trust 10-D table parsers (or the ABS-EE XML asset-level data,
which needs aggregation), then the same test across 5+ issuers.

**Partial test (issuer 8-K instead of trust 10-D).** Capital One files a monthly 8-K (Item 7.01, EX-99.1 "Monthly
Charge-Off and Delinquency Metrics") with an acceptance timestamp. It carries the same domestic-card numbers. Parsed
the net charge-off rate and 30+ delinquency rate. Signal = this month's change minus the same month's change a
year earlier (seasonal). Entry at the first open after acceptance; COF minus XLF; filings within 3 sessions of
earnings dropped. Coverage: 40 months parsed (2022-02..2026-11, from the SEC submissions "recent" window and a
regex that fails on some older layouts). 26 are usable.

| tercile | COF - XLF 5d median | 21d median | 21d win |
|---|---|---|---|
| delinquency worse than seasonal (n 9) | -1.85% | -1.34% | 33% |
| delinquency better (n 9) | -0.46% | -1.81% | 44% |
| charge-offs worse (n 9) | -0.46% | -1.02% | 33% |
| charge-offs better (n 9) | -1.06% | +0.41% | 56% |

- Rank correlations of signal vs forward return are -0.14 to -0.20 at best (right sign, noise-sized on n = 26).
- The worse and better terciles both drift down vs XLF (COF lagged banks in 2022-23 and around the 2025 Discover deal).
  Two OOS months in the "worse" tercile are -6.4% and -2.6%, but 1-3 OOS events per cell cannot carry a verdict.
- COF's series changes definition in 2025: the Discover card book was added. That's another break in an already
  short sample.

**Verdict: no signal shown (n = 26, weak, IS/OOS cells of 1-6); trust-filing version blocked.** Put spreads not
priced. The idea would need 5+ issuers' monthly series, from trust 10-Ds or issuer 8-Ks (SYF, AXP, DFS before 2025,
C/JPM trusts), to reach ~300 issuer-months.
