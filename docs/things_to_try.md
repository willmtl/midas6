# Midas6 things to try

Before using flagship forward returns to evaluate these ideas, work through the [implementation audit and correction checklist](flagship_audit.md).

These are open research questions. Check the [research log](../engine/RESEARCH_LOG.md) and existing experiments before starting. Link any prior work and record what the new test would add.

## Suggested first pass

Start with the registry, then build historical comparisons, strategy health monitoring and a consolidated exposure report. Use those results to design allocation and execution experiments. Start collecting execution observations early so the sample can grow while other work proceeds.

## Research backlog

### 1. Adaptive strategy allocation

- [ ] Test whether regime and strategy health signals improve allocation across rotation, the QQQ wheel, value, momentum and cash. Freeze the allocation rule before each walk-forward window. Compare net returns, drawdown and turnover against fixed weights and equal weights at comparable risk.

### 2. Strategy decay detector

- [ ] Extend [forward scoring](../backend/forward_score.py) to compare realized excess returns, drawdown, signal frequency, win rate and payoff distributions with historical expectations. Replay alerts on held-out periods and measure false alarms and detection delay before using them for allocation.

### 3. Historical market similarity

- [ ] Use [market diary](../engine/diary.py) features such as breadth, volatility, rates, credit spreads and sector leadership to find 20–50 similar past sessions. Use only outcomes available at the query date and space matches apart to avoid counting one episode repeatedly.
- [ ] Show matching dates, sample size, 5-, 20- and 60-session return distributions, adverse moves and strategy results. Compare forecast accuracy with unconditional history and simple regime buckets.

### 4. Options execution intelligence

- [ ] Extend [wheel replay](../engine/live/replay.py) with observed order and quote histories. Capture submissions, modifications, cancellations, partial fills, unfilled orders and subsequent quotes. Keep simulated and observed fills separate.
- [ ] Compare time of day, midpoint limits, repricing and skipping. Measure fill probability, premium after costs, missed trades and adverse price moves after fills.

### 5. Institutional accumulation signals

- [ ] Test whether sequences of dark pool activity, insider buying, unusual options activity, short interest changes, analyst revisions, holdings changes and price-volume divergence outperform individual signals. Use publication timestamps and remove one input at a time to measure its contribution.

### 6. Counterfactual portfolio simulator

- [ ] Replay trades with a one-day entry delay, five extra holding days, the underlying or a benchmark substitute. Preserve cash, collateral and overlapping position constraints. Report paired return differences and check whether patterns persist in a later period.

### 7. Hidden portfolio exposure

- [ ] Combine direct holdings, ETF constituents and option deltas by issuer and sector. Report shared factor exposures, selloff correlations and cash needed for simultaneous assignments. Replay historical crises and hypothetical shocks across all books together.

### 8. Searchable research registry

- [ ] Index ten existing studies first, including rejected ideas. Record hypothesis, parameters, data version, dates, Git commit, benchmark, metrics, held-out results, number of variants, limitations, verdict and links to code and reports.
- [ ] Try finding prior put-sale studies by overnight gap, IV and earnings exclusions. Record missing metadata before automating registration for new runs.

### 9. Earnings contagion

- [ ] Start with semiconductor suppliers after a major chipmaker reports. Define peer groups before each event, align release times with tradable sessions and exclude overlapping peer earnings. Measure immediate reactions, drift and reversals against sector-matched controls.

### 10. Daily AI research briefing

- [ ] Generate a premarket summary of overnight changes, regime shifts, strategy health, positions requiring review, new signals, historical matches and upcoming events. Link claims to timestamped calculations, flag stale inputs and audit a sample against the source data.

## Additional experiments

Start with news versus price reaction and drawdown attribution. Next try staggered rotation, ranking confidence, expected move exhaustion, assignment recovery and corporate language changes, in that order.

### Equity signals

- [ ] **11. Failed breakdown recovery.** Compare stocks reclaiming a 52-week low within three sessions with those that stay below it. Start both groups at the same decision time.
- [ ] **12. Bad news immunity.** Test whether stocks holding steady after negative news outperform peers with similar news.
- [ ] **13. Good news rejection.** Track stocks falling after positive earnings surprises for subsequent weakness.
- [ ] **14. Second-wave momentum.** Compare initial breakouts with second breakouts after a rally and consolidation.
- [ ] **15. Quiet accumulation.** Test whether rising volume during range compression predicts expansion and whether direction is predictable.
- [ ] **16. Relative strength during panic.** Track recovery leadership among stocks that stay positive through consecutive market selloffs.
- [ ] **17. Former leader resurrection.** Compare recovering former leaders with other rebounds after prolonged underperformance.
- [ ] **18. Fundamental acceleration.** Compare changes in revenue growth with growth levels using only published results.

### Options

- [ ] **19. Volatility surface dislocation.** Test whether outliers relative to nearby strikes and expiries normalize after spreads and fees using synchronized executable quotes.
- [ ] **20. Expected move exhaustion.** Freeze the implied move at the start of each week. After an early approach to that boundary, measure continuation, reversal and volatility expansion or contraction.
- [ ] **21. Earnings uncertainty transfer.** Measure changes in implied volatility for peers yet to report after a major company announces. Compare repricing with subsequent realized moves.
- [ ] **22. Assignment recovery.** Compare immediate, delayed, partial and no covered calls after QQQ assignment. Test waiting for a positive session or normalized volatility. Track recovery time, premium, total return and forgone upside.

### Portfolio construction

- [ ] **23. Staggered rotation.** Rebalance a quarter of the book in each of the first four weeks. Compare timing sensitivity, turnover, drawdown and net return with [single-date rotation](../backend/rebalance_timing_study.py).
- [ ] **24. Ranking confidence.** Keep incumbents until a challenger clears a score margin. Compare turnover savings with missed returns.
- [ ] **25. Drawdown source attribution.** List strategy and position losses, inactive strategies, shared exposures, diversifiers and recovery time for each major drawdown. Check against the [swing study](../engine/reports/swing_calls.md).
- [ ] **26. Capital recycling.** Measure genuinely idle capital after reserving collateral and settlement cash. Simulate temporary uses and stress concurrent assignments and withdrawals.

### Alternative data and news

- [ ] **27. Corporate language changes.** Compare risk disclosures and management commentary across consecutive SEC filings. Test returns after publication.
- [ ] **28. Analyst disagreement.** Compare rapidly widening and narrowing estimate dispersion, controlling for changes in analyst coverage.
- [ ] **29. Supply-chain propagation.** Test whether customer earnings and guidance predict supplier outcomes using relationships known at announcement time.
- [ ] **30. Market narrative lifecycle.** Define emergence, acceleration, saturation and exhaustion from news available at each date. Compare subsequent theme returns by phase.
- [ ] **31. News versus price reaction.** Combine items 12 and 13 with positive news followed by gains, negative news followed by losses and neutral news followed by large moves in either direction. Estimate expected reactions from prior events. Test whether the gap between expected and observed reactions predicts returns over 1, 5, 10, 21 and 63 sessions after the reaction window. Control for market, sector, volatility and earnings.

## Engineering work to support the experiments

- [ ] Create a shared experiment runner that saves registry entries and reproducible results.
- [ ] Compare duplicate root and backend scripts, then document the authoritative implementation for each workflow.
- [ ] Add a root README covering architecture, data dependencies and common commands.
- [ ] Update the [engine README](../engine/README.md) to distinguish research, replay and live capabilities.
- [ ] Flag stale marks in forward scoring and distinguish missing quotes from confirmed delistings. Report sensitivity to unresolved recovery values.
- [ ] Add regression cases for duplicate ETF picks, execution timing, financing and partial reporting periods.
- [ ] Track all tested variants per hypothesis, apply multiple-testing controls and reserve an untouched evaluation period.
