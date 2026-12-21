# Midas6 things to try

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

## Engineering work to support the experiments

- [ ] Create a shared experiment runner that saves registry entries and reproducible results.
- [ ] Compare duplicate root and backend scripts, then document the authoritative implementation for each workflow.
- [ ] Add a root README covering architecture, data dependencies and common commands.
- [ ] Update the [engine README](../engine/README.md) to distinguish research, replay and live capabilities.
- [ ] Flag stale marks in forward scoring and distinguish missing quotes from confirmed delistings. Report sensitivity to unresolved recovery values.
- [ ] Add regression cases for duplicate ETF picks, execution timing, financing and partial reporting periods.
- [ ] Track all tested variants per hypothesis, apply multiple-testing controls and reserve an untouched evaluation period.
